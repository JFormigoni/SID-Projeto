from flask import Flask, render_template, jsonify, request
import threading
import time
import random
import requests
import os
from datetime import datetime

app = Flask(__name__)

class RaftNode:
    def __init__(self, node_id, peers):
        self.node_id = node_id
        self.peers = peers
        self.state = "follower"
        self.current_term = 0
        self.voted_for = None
        self.leader_id = None
        self.last_heartbeat = time.time()
        self.election_timeout = random.uniform(1.5, 3.0)
        self.heartbeat_interval = 0.5
        self.is_active = True
        self.votes_received = 0
        self.event_log = []
        self.lock = threading.Lock()
        
    def log_event(self, msg):
        ts = datetime.now().strftime("%H:%M:%S")
        self.event_log.append(f"[{ts}] {msg}")
        if len(self.event_log) > 10:
            self.event_log.pop(0)
    
    def start_election(self):
        with self.lock:
            if not self.is_active:
                return
            self.state = "candidate"
            self.current_term += 1
            self.voted_for = self.node_id
            self.votes_received = 1
            self.log_event(f"eleicao termo {self.current_term}")
        
        for peer in self.peers:
            t = threading.Thread(target=self.request_vote, args=(peer,))
            t.daemon = True
            t.start()
    
    def request_vote(self, peer):
        try:
            r = requests.post(f"{peer}/vote", 
                json={"term": self.current_term, "candidate_id": self.node_id}, 
                timeout=0.5)
            if r.status_code == 200:
                data = r.json()
                with self.lock:
                    if data.get("vote_granted") and self.state == "candidate":
                        self.votes_received += 1
                        # maioria simples
                        if self.votes_received > len(self.peers) // 2:
                            self.become_leader()
        except Exception:
            pass
    
    def become_leader(self):
        self.state = "leader"
        self.leader_id = self.node_id
        self.log_event(f"virei lider termo {self.current_term}")
        t = threading.Thread(target=self.send_heartbeats)
        t.daemon = True
        t.start()
    
    def send_heartbeats(self):
        while self.state == "leader" and self.is_active:
            for peer in self.peers:
                t = threading.Thread(target=self.send_heartbeat, args=(peer,))
                t.daemon = True
                t.start()
            time.sleep(self.heartbeat_interval)
    
    def send_heartbeat(self, peer):
        try:
            requests.post(f"{peer}/heartbeat",
                json={"term": self.current_term, "leader_id": self.node_id}, timeout=0.5)
        except Exception:
            pass
    
    def monitor_election_timeout(self):
        while True:
            time.sleep(0.1)
            if not self.is_active:
                time.sleep(1)
                continue
            
            with self.lock:
                if self.state != "leader":
                    elapsed = time.time() - self.last_heartbeat
                    if elapsed > self.election_timeout:
                        self.log_event("timeout - iniciando eleicao")
                        t = threading.Thread(target=self.start_election)
                        t.daemon = True
                        t.start()
                        self.last_heartbeat = time.time()
                        self.election_timeout = random.uniform(1.5, 3.0)

NODE_ID = os.getenv("NODE_ID", "node1")
PORT = int(os.getenv("PORT", "5000"))
PEERS_STR = os.getenv("PEERS", "")
PEERS = [p.strip() for p in PEERS_STR.split(",") if p.strip()]

raft_node = RaftNode(NODE_ID, PEERS)

t = threading.Thread(target=raft_node.monitor_election_timeout)
t.daemon = True
t.start()

@app.route("/")
def index():
    return render_template("index.html", node_id=NODE_ID, port=PORT)

@app.route("/status")
def status():
    with raft_node.lock:
        return jsonify({
            "node_id": raft_node.node_id,
            "state": raft_node.state,
            "term": raft_node.current_term,
            "leader_id": raft_node.leader_id,
            "is_active": raft_node.is_active,
            "events": raft_node.event_log
        })

@app.route("/cluster")
def cluster():
    info = []
    for peer in PEERS:
        try:
            r = requests.get(f"{peer}/status", timeout=0.5)
            info.append(r.json())
        except Exception:
            info.append({"node_id": peer, "state": "unreachable"})
    
    with raft_node.lock:
        info.append({
            "node_id": raft_node.node_id,
            "state": raft_node.state,
            "term": raft_node.current_term,
            "leader_id": raft_node.leader_id,
            "is_active": raft_node.is_active
        })
    
    return jsonify(info)

@app.route("/vote", methods=["POST"])
def vote():
    data = request.json
    with raft_node.lock:
        if not raft_node.is_active:
            return jsonify({"vote_granted": False}), 503
        
        # atualiza termo se necessario
        if data["term"] > raft_node.current_term:
            raft_node.current_term = data["term"]
            raft_node.state = "follower"
            raft_node.voted_for = None
        
        granted = False
        if data["term"] == raft_node.current_term and raft_node.voted_for is None:
            raft_node.voted_for = data["candidate_id"]
            granted = True
            raft_node.log_event(f"votei em {data['candidate_id']}")
        
        return jsonify({"vote_granted": granted, "term": raft_node.current_term})

@app.route("/heartbeat", methods=["POST"])
def heartbeat():
    data = request.json
    with raft_node.lock:
        if not raft_node.is_active:
            return jsonify({"success": False}), 503
        
        if data["term"] >= raft_node.current_term:
            raft_node.current_term = data["term"]
            raft_node.state = "follower"
            raft_node.leader_id = data["leader_id"]
            raft_node.last_heartbeat = time.time()
            raft_node.voted_for = None
        
        return jsonify({"success": True})

@app.route("/toggle_failure", methods=["POST"])
def toggle_failure():
    with raft_node.lock:
        raft_node.is_active = not raft_node.is_active
        if raft_node.is_active:
            raft_node.log_event("no reativado")
            raft_node.last_heartbeat = time.time()
        else:
            raft_node.log_event("no falhou")
            raft_node.state = "follower"
            raft_node.leader_id = None
        
        return jsonify({"is_active": raft_node.is_active})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=PORT, debug=False)
