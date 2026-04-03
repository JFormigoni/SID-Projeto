# 🔷 Projeto Raft - Consenso Distribuído

Simulação completa do algoritmo Raft com Python, Docker e Kubernetes, incluindo painel web interativo em tempo real.

## 📋 Funcionalidades

- ✅ Eleição de líder automática
- ✅ Heartbeat do líder para followers
- ✅ Nova eleição em caso de falha
- ✅ Painel web em tempo real
- ✅ Simulação de falha de nó
- ✅ Visualização do cluster completo

## 🏗️ Estrutura do Projeto

```
.
├── app.py                  # Lógica do nó Raft e rotas web
├── templates/
│   └── index.html         # Painel visual interativo
├── static/
│   └── style.css          # Estilo do painel
├── Dockerfile             # Imagem Docker
├── docker-compose.yml     # Orquestração local (3 nós)
├── requirements.txt       # Dependências Python
└── k8s/                   # Arquivos Kubernetes
    ├── configmap.yaml
    ├── service.yaml
    └── statefulset.yaml
```

## 🚀 Rodar Localmente com Docker Compose

```bash
docker compose up --build
```

Abra no navegador:
- http://localhost:5001 (Node 1)
- http://localhost:5002 (Node 2)
- http://localhost:5003 (Node 3)

## 🧪 Como Testar

1. **Identificar o líder**: Veja qual nó está marcado como LEADER no painel
2. **Simular falha**: Clique em "Simular Falha" no nó líder
3. **Observar eleição**: Outro nó deverá assumir como líder automaticamente
4. **Reativar nó**: Clique em "Reativar Nó" para trazer o nó de volta
5. **Histórico**: Veja o histórico de eventos em cada card

## 📊 Endpoints da API

```bash
# Status do nó
curl http://localhost:5001/status

# Visão do cluster
curl http://localhost:5001/cluster

# Simular falha/reativar
curl -X POST http://localhost:5001/toggle_failure
```

## 🐳 Deploy no Kubernetes

### 1. Gerar a imagem

```bash
docker build -t raft-project-webui:latest .
```

### 2. Aplicar no Kubernetes

```bash
kubectl apply -f k8s/configmap.yaml
kubectl apply -f k8s/service.yaml
kubectl apply -f k8s/statefulset.yaml
```

### 3. Verificar

```bash
# Ver pods
kubectl get pods

# Ver logs
kubectl logs raft-0

# Port forward para acessar
kubectl port-forward raft-0 5001:5000
```

Acesse: http://localhost:5001

## 🎯 Experimentos Sugeridos

1. **Identificar líder e followers**: Observe os estados no painel
2. **Derrubar o líder**: Simule falha e veja nova eleição
3. **Múltiplas falhas**: Derrube 2 nós e veja que não há consenso
4. **Recuperação**: Reative os nós e observe a sincronização

## 🔧 Configurações

Você pode ajustar os timeouts no código `app.py`:

- `election_timeout`: 1.5-3.0 segundos (randomizado)
- `heartbeat_interval`: 0.5 segundos

## 📚 Sobre o Algoritmo Raft

O Raft é um algoritmo de consenso distribuído que garante que múltiplos servidores concordem sobre o estado de um sistema, mesmo em caso de falhas.

Estados dos nós:
- **Follower**: Estado inicial, recebe heartbeats do líder
- **Candidate**: Inicia eleição quando não recebe heartbeat
- **Leader**: Envia heartbeats e coordena o cluster

## 🎨 Interface Web

O painel mostra:
- Estado atual do nó (Leader/Follower/Candidate)
- Termo atual da eleição
- Quem é o líder
- Status ativo/falho
- Histórico de eventos
- Visão geral do cluster

## 📝 Licença

Projeto educacional - livre para uso e modificação.
