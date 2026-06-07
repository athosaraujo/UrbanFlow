import json
import random
import time
import math
from datetime import datetime
import paho.mqtt.client as mqtt

BROKER_HOST = 'ec2-54-227-217-133.compute-1.amazonaws.com'
BROKER_PORT  = 1883
TICK         = 3  # seconds between updates

# ============================================================
# ROUTES (Belém, PA) — circular waypoints
# ============================================================

ROTAS = [
    [   # Route 1 — Centro → Ver-o-Peso → Doca
        (-1.4558, -48.4902), (-1.4572, -48.4880), (-1.4590, -48.4855),
        (-1.4610, -48.4830), (-1.4630, -48.4810), (-1.4648, -48.4792),
        (-1.4663, -48.4775), (-1.4645, -48.4758), (-1.4620, -48.4740),
        (-1.4600, -48.4760), (-1.4580, -48.4790), (-1.4558, -48.4902),
    ],
    [   # Route 2 — Nazaré → Batista Campos → Marco
        (-1.4620, -48.5010), (-1.4600, -48.4980), (-1.4575, -48.4960),
        (-1.4550, -48.4940), (-1.4530, -48.4920), (-1.4510, -48.4900),
        (-1.4495, -48.4870), (-1.4510, -48.4845), (-1.4535, -48.4860),
        (-1.4560, -48.4880), (-1.4590, -48.4950), (-1.4620, -48.5010),
    ],
    [   # Route 3 — Umarizal → Reduto → Comércio
        (-1.4485, -48.4744), (-1.4500, -48.4770), (-1.4520, -48.4800),
        (-1.4540, -48.4825), (-1.4560, -48.4850), (-1.4575, -48.4870),
        (-1.4555, -48.4890), (-1.4530, -48.4870), (-1.4510, -48.4845),
        (-1.4495, -48.4810), (-1.4485, -48.4775), (-1.4485, -48.4744),
    ],
]

# ============================================================
# VEHICLE STATE
# ============================================================

class EstadoVeiculo:
    def __init__(self, veiculo_id, placa, motorista, rota):
        self.veiculo_id      = veiculo_id
        self.placa           = placa
        self.motorista       = motorista
        self.rota            = rota
        self.waypoint_idx    = 0
        self.progresso       = 0.0

        self.latitude        = rota[0][0]
        self.longitude       = rota[0][1]

        self.velocidade      = 0.0
        self.velocidade_alvo = random.uniform(30, 60)
        self.combustivel     = random.uniform(60, 100)
        self.motor_ligado    = True
        self.agressividade   = random.uniform(0.3, 1.0)
        self.em_semaforo     = False
        self.tempo_semaforo  = 0

    def _dist(self, a, b):
        dlat = (b[0] - a[0]) * 111.0
        dlon = (b[1] - a[1]) * 111.0 * math.cos(math.radians(a[0]))
        return math.sqrt(dlat**2 + dlon**2)

    def atualizar(self):
        # Traffic light logic
        if self.em_semaforo:
            self.tempo_semaforo -= 1
            if self.tempo_semaforo <= 0:
                self.em_semaforo = False
                self.velocidade_alvo = random.uniform(
                    20 + 30 * self.agressividade,
                    50 + 40 * self.agressividade
                )
        elif random.random() < 0.04:
            self.em_semaforo    = True
            self.tempo_semaforo = random.randint(2, 5)
            self.velocidade_alvo = 0
        elif random.random() < 0.15:
            v_min = 20 + 30 * self.agressividade
            v_max = 50 + 50 * self.agressividade
            self.velocidade_alvo = random.uniform(v_min, min(v_max, 110))

        # Acceleration / braking physics
        delta = self.velocidade_alvo - self.velocidade
        if delta > 0:
            accel = min(delta, 4 + 8 * self.agressividade)
        else:
            accel = max(delta, -(6 + 10 * self.agressividade))
        accel += random.gauss(0, 0.5)
        self.velocidade = max(0.0, min(self.velocidade + accel, 120.0))

        # Fuel consumption
        consumo = 0.004 + self.velocidade * 0.00015 + max(0, accel) * 0.0008
        self.combustivel = max(0.0, self.combustivel - consumo)
        if self.combustivel < 8:
            self.combustivel = random.uniform(85, 100)

        # Position along route
        if self.velocidade > 0:
            wp_cur  = self.rota[self.waypoint_idx]
            wp_next = self.rota[(self.waypoint_idx + 1) % len(self.rota)]
            dist    = self._dist(wp_cur, wp_next)

            km_tick = (self.velocidade / 3600) * TICK
            self.progresso += km_tick / dist if dist > 0 else 1.0

            if self.progresso >= 1.0:
                self.progresso   -= 1.0
                self.waypoint_idx = (self.waypoint_idx + 1) % len(self.rota)
                wp_cur  = self.rota[self.waypoint_idx]
                wp_next = self.rota[(self.waypoint_idx + 1) % len(self.rota)]

            t = self.progresso
            self.latitude  = wp_cur[0] + t * (wp_next[0] - wp_cur[0])
            self.longitude = wp_cur[1] + t * (wp_next[1] - wp_cur[1])
            self.latitude  += random.gauss(0, 0.00001)
            self.longitude += random.gauss(0, 0.00001)

        self.motor_ligado = self.velocidade > 0 or self.em_semaforo

    def payload(self):
        return {
            "veiculo_id"  : self.veiculo_id,
            "placa"       : self.placa,
            "motorista"   : self.motorista,
            "latitude"    : round(self.latitude, 7),
            "longitude"   : round(self.longitude, 7),
            "velocidade"  : round(self.velocidade, 1),
            "combustivel" : round(self.combustivel, 1),
            "motor_ligado": self.motor_ligado,
            "em_semaforo" : self.em_semaforo,
            "timestamp"   : datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }

# ============================================================
# VEHICLES — IDs must match DB veiculos.id
# ============================================================

veiculos = [
    EstadoVeiculo(1, "JVM1A23", "Carlos Silva",  ROTAS[0]),
    EstadoVeiculo(2, "QDX4B91", "Mariana Costa", ROTAS[1]),
    EstadoVeiculo(3, "OTZ7C45", "Rafael Souza",  ROTAS[2]),
]

# ============================================================
# MQTT
# ============================================================

def on_connect(client, userdata, flags, rc):
    if rc == 0:
        print("✅ Conectado ao broker MQTT!")
    else:
        print(f"❌ Erro MQTT: {rc}")

def on_disconnect(client, userdata, rc):
    print("⚠️  Desconectado do broker.")

def main():
    client = mqtt.Client(client_id="simulador_urbanflow")
    client.on_connect    = on_connect
    client.on_disconnect = on_disconnect

    print("Conectando ao broker MQTT...")
    client.connect(BROKER_HOST, BROKER_PORT, 60)
    client.loop_start()

    try:
        while True:
            for v in veiculos:
                v.atualizar()
                dados   = v.payload()
                topico  = f"urbanflow/veiculo/{dados['veiculo_id']}/telemetria"
                payload = json.dumps(dados, ensure_ascii=False)

                client.publish(topico, payload)

                print("=" * 55)
                print(f"[{dados['timestamp']}] V{dados['veiculo_id']} {dados['placa']}")
                print(f"  📍 {dados['latitude']}, {dados['longitude']}")
                print(f"  ⚡ {dados['velocidade']} km/h  ⛽ {dados['combustivel']}%")
                status = "🔴 SEMÁFORO" if dados["em_semaforo"] else ("🟢 EM ROTA" if dados["motor_ligado"] else "⚫ PARADO")
                print(f"  {status}")

                if dados["velocidade"] > 80:
                    print("  ⚠️  EXCESSO DE VELOCIDADE")
                if dados["combustivel"] < 15:
                    print("  ⚠️  COMBUSTÍVEL BAIXO")

            time.sleep(TICK)

    except KeyboardInterrupt:
        print("\n⏹ Encerrando simulador...")
    finally:
        client.loop_stop()
        client.disconnect()

if __name__ == "__main__":
    main()
