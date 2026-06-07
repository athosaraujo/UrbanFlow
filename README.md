# Relatório Técnico: Projeto UrbanFlow

Declaração do uso de IA Generativa: O código e relatório foram gerados com auxílio de inteligência artificial, utilizando o assistente de IA Claude Code para revisão e correção de erros. A precisão e integridade do conteúdo foram validadas pelos alunos, garantindo que o relatório reflete fielmente os resultados obtidos durante o desenvolvimento do projeto.

## 1. Visão Geral do Projeto

**UrbanFlow** é uma solução IoT end-to-end para gestão inteligente de frotas, desenvolvida como projeto final de Engenharia da Computação. O sistema implementa monitoramento em tempo real de veículos utilizando arquitetura em nuvem AWS, integrando dispositivos IoT (simulados), broker MQTT, banco de dados relacional, armazenamento de objetos e dashboard web interativo.

---

## 2. Requisitos e Objetivos

### 2.1 Objetivos de Aprendizagem

- Projetar arquiteturas distribuídas integrando IoT e serviços de nuvem
- Configurar VPC na AWS com segmentação de sub-redes públicas e privadas
- Implementar pipeline completo de dados: coleta → envio → persistência → processamento → visualização
- Aplicar boas práticas de segurança de rede com Security Groups
- Provisionar EC2, RDS e S3 com comunicação adequada

### 2.2 Requisitos Técnicos Implementados

**Arquitetura de Rede:**
- VPC dedicada com sub-redes pública e privada
- Internet Gateway e tabelas de rotas configuradas
- Security Groups segmentados por função

**Camada de Aplicação:**
- EC2 com broker MQTT (porta 1883)
- EC2 com backend/dashboard (porta 8501)

**Camada de Persistência:**
- RDS MySQL 100GB em sub-rede privada
- Acesso restrito apenas à EC2 do backend

**Armazenamento:**
- Bucket S3 para relatórios, GeoJSON e tracklogs

**Camada IoT:**
- Simulador Python publicando dados via MQTT

### 2.3 Temática: UrbanFlow - Gestão Inteligente de Frotas

**Sensores Monitorados:**
- GPS (latitude/longitude)
- Velocidade
- Nível de combustível
- Status do motor

**Funcionalidades da Aplicação Web:**
- Mapa com posição atual da frota em tempo real
- Relatório de telemetria por veículo
- Alertas de excesso de velocidade e combustível baixo
- Analytics com gráficos de velocidade e consumo

---

## 3. Status de Implementação

### 3.1 Componentes Concluídos

**VPC e Rede:**
- VPC dedicada criada para compartimentalização do projeto
- Sub-redes configuradas para comunicação entre componentes

**EC2 (2 instâncias t3.micro):**
- **EC2 MQTT:** Broker MQTT com porta 1883 liberada apenas para IP do simulador
- **EC2 Backend/Dashboard:** Backend subscriber + dashboard Streamlit (porta 8501 pública)

**Armazenamento:**
- **RDS MySQL:** 100GB conectado diretamente à EC2 do backend (princípio do mínimo privilégio)
- **S3 Bucket:** Armazena relatórios CSV, arquivos GeoJSON e tracklogs históricos

**Aplicação:**
- Backend subscriber lê servidor MQTT e insere dados no banco
- Dashboard consulta banco e acompanha viagens em tempo real

---

## 4. Arquitetura Técnica e Implementação

### 4.1 Simulador IoT ([`simulador.py`](simulador.py))

**Tecnologias:** Python, paho-mqtt

**Funcionalidades:**
- Simula 3 veículos com rotas circulares em Belém/PA
- Física realista: aceleração, frenagem, semáforos, consumo de combustível
- Publica telemetria a cada 3 segundos via MQTT

**Estrutura de Dados:**
```json
{
    "veiculo_id": 1,
    "placa": "JVM1A23",
    "motorista": "Carlos Silva",
    "latitude": -1.4558,
    "longitude": -48.4902,
    "velocidade": 45.3,
    "combustivel": 78.5,
    "motor_ligado": true,
    "em_semaforo": false,
    "timestamp": "2026-06-07 18:30:45"
}
```

**Rotas Implementadas:**
1. **Rota 1:** Centro → Ver-o-Peso → Doca (12 waypoints)
2. **Rota 2:** Nazaré → Batista Campos → Marco (12 waypoints)
3. **Rota 3:** Umarizal → Reduto → Comércio (12 waypoints)

**Características Avançadas:**
- Agressividade variável por motorista (0.3-1.0)
- Lógica de semáforos com paradas de 2-5 ticks
- Reabastecimento automático quando combustível < 8%
- Ruído gaussiano nas coordenadas GPS para realismo

### 4.2 Backend Subscriber ([`backend.py`](backend.py))

**Tecnologias:** Python, paho-mqtt, mysql-connector, dotenv

**Arquitetura:**
- Subscriber MQTT conectado ao broker na EC2 dedicada
- Processa mensagens em tempo real do tópico `urbanflow/#`
- Persiste dados no RDS MySQL
- Sistema de alertas com cooldown de 30 segundos

**Funcionalidades Principais:**

1. **Gerenciamento de Viagens:**
   - Cache de viagens ativas por veículo
   - Criação automática de novas viagens quando necessário
   - Associação de rotas predefinidas (origem/destino)

2. **Persistência de Posições GPS:**
   - Inserção em [`posicoes_gps`](sql-scripts/create_db.sql) com todos os dados de telemetria
   - Relacionamento com viagem ativa via FK

3. **Sistema de Alertas:**
   - **Velocidade:** Alerta crítico quando > 80 km/h (configurável via `SPEED_LIMIT`)
   - **Combustível:** Alerta médio quando < 15% (configurável via `FUEL_MIN`)
   - Cooldown para evitar spam de alertas
   - Persistência em tabela [`alertas`](sql-scripts/create_db.sql)

4. **Reconexão Automática:**
   - Reconexão MySQL com verificação de estado
   - Reconexão MQTT com delay exponencial (1-30s)

**Configuração via Variáveis de Ambiente:**
```bash
MQTT_HOST, MQTT_PORT, MQTT_TOPIC
DB_HOST, DB_USER, DB_PASSWORD, DB_NAME
SPEED_LIMIT, FUEL_MIN
```

### 4.3 Dashboard Web ([`frontend.py`](frontend.py))

**Tecnologias:** Streamlit, Folium, Pandas, mysql-connector

**Interface:** Dark theme industrial/utilitarian com fontes customizadas (Barlow, Share Tech Mono)

**Estrutura de 4 Abas:**

#### 1. 🗺️ MAP
- Mapa interativo com tiles CartoDB dark_matter
- Marcadores customizados por veículo (cores distintas)
- Trilhas de rota com histórico de 80 posições
- Modo "Follow Vehicle" com zoom automático
- Popups com telemetria detalhada

#### 2. 🚨 ALERTS
- Resumo de alertas críticos vs. avisos
- Lista de alertas recentes com badges coloridos
- Tabela completa de log de alertas
- Filtros por criticidade (alta/média)

#### 3. 🚌 FLEET
- Cards por veículo com informações do motorista
- Telemetria ao vivo: velocidade, combustível, status do motor
- Barras de progresso visuais
- Coordenadas GPS precisas
- Tabela raw de dados da frota

#### 4. 📊 ANALYTICS
- Gráficos de velocidade média por veículo
- Gráficos de combustível médio por veículo
- Timeline de velocidade com múltiplas séries
- Tabela de telemetria bruta

**Métricas em Tempo Real:**
- Veículos ativos e viagens em progresso
- Total de pontos GPS registrados
- Velocidade média (últimos 5 minutos)
- Alertas do dia (total e críticos)

**Recursos Avançados:**
- Auto-refresh configurável (10/30/60s)
- Cache de queries com TTL (5-10s)
- Reconexão automática ao banco
- Status live/paused com indicador visual
- Sidebar com status da frota em tempo real

### 4.4 Upload S3 ([`upload_s3.py`](upload_s3.py))

**Tecnologias:** boto3, pandas, mysql-connector

**Funcionalidades de Exportação:**

1. **Relatório de Motoristas** (`exportar_motoristas()`):
   - Agregação de estatísticas por motorista
   - Métricas: total de posições, velocidade média/máxima, total de alertas
   - Formato: CSV em `s3://bucket/motoristas/motoristas_YYYYMMDD.csv`

2. **Relatório de Alertas** (`exportar_alertas()`):
   - Exportação completa de alertas com contexto
   - Formato: CSV em `s3://bucket/alertas/alertas_YYYYMMDD.csv`

3. **Tracklogs CSV** (`exportar_tracklogs_csv()`):
   - Histórico de posições por viagem
   - Formato: CSV em `s3://bucket/tracklogs/csv/viagem_{id}.csv`

4. **Tracklogs GeoJSON** (`exportar_tracklogs_geojson()`):
   - Rotas em formato GeoJSON (LineString)
   - Compatível com ferramentas GIS
   - Formato: `s3://bucket/tracklogs/geojson/viagem_{id}.geojson`

**Estrutura GeoJSON:**
```json
{
    "type": "Feature",
    "properties": {"viagem_id": 1},
    "geometry": {
        "type": "LineString",
        "coordinates": [[lng, lat], ...]
    }
}
```

### 4.5 Banco de Dados ([`sql-scripts/create_db.sql`](sql-scripts/create_db.sql))

**SGBD:** MySQL (RDS)

**Modelagem Relacional (5 tabelas):**

#### 1. `motoristas` (PK: id)
- `nome`, `cnh`, `telefone`
- 3 motoristas pré-cadastrados

#### 2. `veiculos` (PK: id, FK: motorista_id)
- `placa` (UNIQUE), `modelo`, `status`
- 3 veículos pré-cadastrados
- Relacionamento 1:N com motoristas

#### 3. `viagens` (PK: id, FK: veiculo_id)
- `origem`, `destino`, `data_inicio`, `data_fim`
- Viagens iniciais pré-criadas
- Relacionamento 1:N com veículos

#### 4. `posicoes_gps` (PK: id, FK: viagem_id)
- `latitude`, `longitude` (DECIMAL 10,7)
- `velocidade`, `combustivel` (DECIMAL 5,2)
- `motor_ligado` (BOOLEAN)
- `criado_em` (DATETIME)
- Relacionamento 1:N com viagens

#### 5. `alertas` (PK: id, FK: veiculo_id)
- `tipo`, `mensagem`, `criticidade`
- `criado_em` (DATETIME)
- Relacionamento 1:N com veículos

**Relacionamentos:**
```
motoristas (1) ──→ (N) veiculos (1) ──→ (N) viagens (1) ──→ (N) posicoes_gps
                   veiculos (1) ──→ (N) alertas
```

**Script de Reset** ([`reset_db.sql`](sql-scripts/reset_db.sql)):
- Trunca tabelas respeitando foreign keys
- Reinicia AUTO_INCREMENT
- Mantém motoristas e veículos cadastrados

---

## 5. Tecnologias e Frameworks

### 5.1 Backend
- **Python 3.x:** Linguagem principal
- **paho-mqtt:** Cliente MQTT para pub/sub
- **mysql-connector-python:** Driver MySQL
- **python-dotenv:** Gerenciamento de variáveis de ambiente
- **boto3:** SDK AWS para S3
- **pandas:** Manipulação de dados e exportação

### 5.2 Frontend
- **Streamlit:** Framework web para dashboards
- **Folium:** Mapas interativos (Leaflet.js)
- **streamlit-folium:** Integração Streamlit + Folium
- **Pandas:** Análise e visualização de dados

### 5.3 Infraestrutura AWS
- **VPC:** Rede virtual privada isolada
- **EC2:** 2x t3.micro (MQTT broker + Backend/Dashboard)
- **RDS:** MySQL 100GB em sub-rede privada
- **S3:** Armazenamento de objetos (relatórios, GeoJSON)
- **Security Groups:** Firewall por instância
- **Internet Gateway:** Acesso externo para sub-rede pública

### 5.4 Protocolo IoT
- **MQTT:** Protocolo pub/sub leve para IoT
- **Broker:** Eclipse Mosquitto (presumido)
- **Tópicos:** `urbanflow/veiculo/{id}/telemetria`

---

## 6. Pontos de Integração

### 6.1 Simulador → MQTT Broker
- **Protocolo:** MQTT sobre TCP
- **Porta:** 1883 (não-TLS)
- **Frequência:** Publicação a cada 3 segundos
- **QoS:** 0 (fire-and-forget)
- **Tópico:** `urbanflow/veiculo/{veiculo_id}/telemetria`

### 6.2 MQTT Broker → Backend Subscriber
- **Protocolo:** MQTT sobre TCP
- **Subscrição:** `urbanflow/#` (wildcard)
- **Processamento:** Assíncrono via callbacks
- **Reconexão:** Automática com backoff exponencial

### 6.3 Backend → RDS MySQL
- **Protocolo:** MySQL protocol (porta 3306)
- **Conexão:** Persistente com reconexão automática
- **Transações:** Auto-commit por operação
- **Pool:** Conexão única com cache de viagens

### 6.4 Dashboard → RDS MySQL
- **Protocolo:** MySQL protocol
- **Cache:** Streamlit cache_data com TTL 5-10s
- **Queries:** Read-only, otimizadas com JOINs
- **Reconexão:** Automática via decorator

### 6.5 Upload Script → S3
- **Protocolo:** HTTPS (boto3)
- **Autenticação:** IAM role (LabRole)
- **Região:** us-east-1
- **Formato:** CSV e GeoJSON
- **Estrutura:** Organizada por tipo (motoristas/, alertas/, tracklogs/)

---

## 7. Segurança e Boas Práticas

### 7.1 Segurança de Rede
- **VPC isolada:** Recursos compartimentalizados
- **Sub-rede privada:** RDS inacessível externamente
- **Security Groups:**
  - MQTT: Porta 1883 apenas para IP do simulador
  - Dashboard: Porta 8501 pública
  - RDS: Porta 3306 apenas para EC2 backend

### 7.2 Segurança de Dados
- **Credenciais:** Gerenciadas via variáveis de ambiente (`.env`)
- **IAM:** LabRole pré-configurado com permissões adequadas
- **Princípio do mínimo privilégio:** RDS acessível apenas pelo backend

### 7.3 Boas Práticas de Código
- **Separação de responsabilidades:** Simulador, backend, frontend, upload separados
- **Configuração externa:** Todas as configs via environment variables
- **Tratamento de erros:** Try-catch com logging detalhado
- **Reconexão automática:** Resiliência em caso de falhas de rede
- **Cache inteligente:** Reduz carga no banco sem comprometer atualização
- **Cooldown de alertas:** Evita spam no sistema

---

## 8. Fluxo de Dados Completo

```
[Simulador Python]
    ↓ MQTT publish (3s)
[EC2 MQTT Broker]
    ↓ MQTT subscribe
[Backend Subscriber]
    ↓ INSERT
[RDS MySQL]
    ↑ SELECT (cache 5s)
[Dashboard Streamlit] ← Usuário (navegador)
    
[Backend] → [S3] (relatórios periódicos)
```

---

## 9. Destaques Técnicos

### 9.1 Simulador Realista
- Física de movimento com aceleração/frenagem
- Comportamento variável por motorista (agressividade)
- Semáforos aleatórios com paradas temporárias
- Consumo de combustível proporcional à velocidade e aceleração
- Ruído GPS para simular imprecisão real

### 9.2 Backend Robusto
- Cache de viagens ativas para performance
- Sistema de alertas com cooldown anti-spam
- Reconexão automática em caso de falhas
- Logs detalhados com emojis para facilitar debug

### 9.3 Dashboard Profissional
- Design dark theme industrial/utilitarian
- Mapas interativos com trilhas de rota
- Modo "follow vehicle" com zoom automático
- Métricas em tempo real com auto-refresh
- Analytics com múltiplos gráficos
- Interface responsiva e intuitiva

### 9.4 Exportação S3 Completa
- Múltiplos formatos (CSV, GeoJSON)
- Organização hierárquica no bucket
- Compatibilidade com ferramentas GIS
- Relatórios agregados por motorista

---

## 10. Conclusão

O projeto **UrbanFlow** implementa com sucesso todos os requisitos técnicos da ementa, demonstrando domínio completo de:

✅ Arquitetura distribuída IoT + Cloud  
✅ Configuração de VPC com segmentação de rede  
✅ Provisionamento de EC2, RDS e S3  
✅ Pipeline completo de dados (coleta → persistência → visualização)  
✅ Protocolo MQTT para comunicação IoT  
✅ Banco de dados relacional com 5 tabelas e FKs  
✅ Dashboard web interativo em tempo real  
✅ Armazenamento de artefatos no S3  
✅ Boas práticas de segurança e código  

O sistema está funcional, escalável e pronto para demonstração ao vivo, atendendo plenamente aos objetivos de aprendizagem do projeto final.

---

## Referências

- AWS Academy Learner Lab Documentation
- Eclipse Mosquitto MQTT Broker
- Streamlit Documentation
- Folium/Leaflet.js Documentation
- MySQL Documentation
- Python paho-mqtt Library
- boto3 AWS SDK for Python

---

**Projeto:** UrbanFlow - Gestão Inteligente de Frotas  
**Curso:** Engenharia da Computação  
**Disciplina:** Projeto em IOT