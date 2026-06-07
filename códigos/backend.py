import json
import os
import time
import traceback

import mysql.connector
import paho.mqtt.client as mqtt
from dotenv import load_dotenv

load_dotenv()

BROKER_HOST = os.getenv("MQTT_HOST")
BROKER_PORT = int(os.getenv("MQTT_PORT", 1883))
TOPIC = os.getenv("MQTT_TOPIC", "urbanflow/#")

DB_CONFIG = {
    "host": os.getenv("DB_HOST"),
    "user": os.getenv("DB_USER"),
    "password": os.getenv("DB_PASSWORD"),
    "database": os.getenv("DB_NAME"),
}

SPEED_LIMIT = int(os.getenv("SPEED_LIMIT", 80))
FUEL_MIN = int(os.getenv("FUEL_MIN", 15))


class Database:
    def __init__(self):
        self.conn = None
        self.cursor = None
        self.connect()

    def connect(self):
        try:
            self.conn = mysql.connector.connect(**DB_CONFIG)
            self.cursor = self.conn.cursor()
            print("✅ MySQL conectado.")
        except Exception as e:
            print(f"❌ Erro ao conectar MySQL: {e}")
            self.conn = None
            self.cursor = None

    def ensure_connected(self):
        try:
            if self.conn is None or not self.conn.is_connected():
                print("🔄 Reconectando MySQL...")
                self.connect()
        except Exception:
            self.connect()

    def execute(self, query, params=None):
        self.ensure_connected()
        self.cursor.execute(query, params or ())

    def fetchone(self):
        return self.cursor.fetchone()

    def commit(self):
        self.conn.commit()

    @property
    def lastrowid(self):
        return self.cursor.lastrowid


db = Database()

_viagem_cache: dict[int, int] = {}
_veiculo_info: dict[int, dict] = {}

ROTAS = {
    1: ("Belém - Centro", "Ananindeua"),
    2: ("Belém - Umarizal", "Icoaraci"),
    3: ("Belém - Batista Campos", "Marituba"),
}


def carregar_info_veiculo(veiculo_id: int) -> dict | None:
    if veiculo_id in _veiculo_info:
        return _veiculo_info[veiculo_id]

    try:
        db.execute(
            """
            SELECT id, placa, motorista_id
            FROM veiculos
            WHERE id = %s
            """,
            (veiculo_id,),
        )

        row = db.fetchone()

        if row:
            info = {
                "id": row[0],
                "placa": row[1],
                "motorista_id": row[2],
            }
            _veiculo_info[veiculo_id] = info
            return info

    except Exception:
        traceback.print_exc()

    return None


def obter_ou_criar_viagem(veiculo_id: int) -> int | None:
    if veiculo_id in _viagem_cache:
        return _viagem_cache[veiculo_id]

    try:
        db.execute(
            """
            SELECT id
            FROM viagens
            WHERE veiculo_id = %s
              AND data_fim IS NULL
            ORDER BY id DESC
            LIMIT 1
            """,
            (veiculo_id,),
        )

        row = db.fetchone()

        if row:
            viagem_id = row[0]
            print(
                f"📋 Viagem existente para veículo {veiculo_id}: "
                f"viagem_id={viagem_id}"
            )
        else:
            origem, destino = ROTAS.get(
                veiculo_id,
                ("Origem", "Destino")
            )

            db.execute(
                """
                INSERT INTO viagens
                    (veiculo_id, origem, destino, data_inicio)
                VALUES
                    (%s, %s, %s, NOW())
                """,
                (veiculo_id, origem, destino),
            )

            db.commit()
            viagem_id = db.lastrowid

            print(
                f"🚌 Nova viagem criada: veículo {veiculo_id} → "
                f"viagem_id={viagem_id} ({origem} → {destino})"
            )

        _viagem_cache[veiculo_id] = viagem_id
        return viagem_id

    except Exception:
        print("❌ Erro ao obter/criar viagem:")
        traceback.print_exc()
        return None


_last_alert: dict[tuple, float] = {}
ALERT_COOLDOWN = 30


def registrar_alerta(
    veiculo_id: int,
    tipo: str,
    mensagem: str,
    criticidade: str = "media",
):
    now = time.time()
    key = (veiculo_id, tipo)

    if now - _last_alert.get(key, 0) < ALERT_COOLDOWN:
        return

    try:
        db.execute(
            """
            INSERT INTO alertas
                (veiculo_id, tipo, mensagem, criticidade)
            VALUES
                (%s, %s, %s, %s)
            """,
            (veiculo_id, tipo, mensagem, criticidade),
        )

        db.commit()
        _last_alert[key] = now

        icon = "🚨" if criticidade == "alta" else "⚠️"

        print(
            f"  {icon} ALERTA [{criticidade.upper()}] "
            f"V{veiculo_id}: {mensagem}"
        )

    except Exception:
        print("❌ Erro ao salvar alerta:")
        traceback.print_exc()


def verificar_alertas(veiculo_id: int, d: dict):
    vel = d.get("velocidade", 0)
    comb = d.get("combustivel", 100)
    placa = d.get("placa", f"V{veiculo_id}")

    if vel > SPEED_LIMIT:
        registrar_alerta(
            veiculo_id,
            "VELOCIDADE",
            f"{placa} em {vel} km/h (limite {SPEED_LIMIT} km/h)",
            "alta",
        )

    if comb < FUEL_MIN:
        registrar_alerta(
            veiculo_id,
            "COMBUSTIVEL",
            f"{placa} com combustível baixo: {comb}%",
            "media",
        )


def salvar_posicao(d: dict):
    try:
        veiculo_id = d.get("veiculo_id")

        if not veiculo_id:
            print("⚠️ Payload sem veiculo_id, ignorado.")
            return

        viagem_id = obter_ou_criar_viagem(veiculo_id)

        if viagem_id is None:
            return

        db.execute(
            """
            INSERT INTO posicoes_gps
                (
                    viagem_id,
                    latitude,
                    longitude,
                    velocidade,
                    combustivel,
                    motor_ligado
                )
            VALUES
                (%s, %s, %s, %s, %s, %s)
            """,
            (
                viagem_id,
                d["latitude"],
                d["longitude"],
                d["velocidade"],
                d["combustivel"],
                d["motor_ligado"],
            ),
        )

        db.commit()

        verificar_alertas(veiculo_id, d)

        flags = []

        if d.get("velocidade", 0) > SPEED_LIMIT:
            flags.append("⚡SPEED")

        if d.get("combustivel", 100) < FUEL_MIN:
            flags.append("⛽LOW")

        if d.get("em_semaforo"):
            flags.append("🔴STOP")

        flag_str = "  " + " ".join(flags) if flags else ""

        print(
            f"  ✔ V{veiculo_id} ({d.get('placa', '?')}) | "
            f"{d['velocidade']} km/h | "
            f"{d['combustivel']}% comb{flag_str}"
        )

    except Exception:
        print("❌ Erro ao salvar posição:")
        traceback.print_exc()
        _viagem_cache.pop(d.get("veiculo_id"), None)


def on_connect(client, userdata, flags, rc):
    if rc == 0:
        print("✅ MQTT conectado.")
        client.subscribe(TOPIC)
        print(f"📡 Inscrito em: {TOPIC}")
    else:
        print(f"❌ Erro MQTT rc={rc}")


def on_disconnect(client, userdata, rc):
    print("⚠️ MQTT desconectado. Reconectando...")


def on_message(client, userdata, msg):
    try:
        data = json.loads(msg.payload.decode())

        print(
            f"\n[{data.get('timestamp', '?')}] "
            f"{msg.topic}"
        )

        salvar_posicao(data)

    except json.JSONDecodeError:
        print(f"❌ Payload inválido em {msg.topic}")

    except Exception:
        print("❌ Erro em on_message:")
        traceback.print_exc()


def main():
    client = mqtt.Client(client_id="urbanflow_subscriber")

    username = os.getenv("MQTT_USERNAME")
    password = os.getenv("MQTT_PASSWORD")

    if username:
        client.username_pw_set(username, password)

    client.on_connect = on_connect
    client.on_disconnect = on_disconnect
    client.on_message = on_message

    client.reconnect_delay_set(
        min_delay=1,
        max_delay=30,
    )

    print("Conectando ao broker MQTT...")

    client.connect(
        BROKER_HOST,
        BROKER_PORT,
        keepalive=60,
    )

    try:
        client.loop_forever()

    except KeyboardInterrupt:
        print("\n⏹ Encerrando subscriber...")

    finally:
        client.disconnect()


if __name__ == "__main__":
    main()