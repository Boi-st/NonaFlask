# app.py
# Flask app que usa OpenRouter para conversar como "La Nona"

from flask import Flask, render_template, request, jsonify
import requests
import time
import threading
import html
import logging

from config import (
    OPENROUTER_API_KEY,
    OPENROUTER_URL,
    OPENROUTER_MODEL,
    SYSTEM_PROMPT,
    TIMEOUT,
    RETRIES,
    MAX_HISTORY,
    MAX_TOKENS,
    TEMPERATURE,
)

app = Flask(__name__, static_folder="static", template_folder="templates")

# Cabeceras para OpenRouter
HEADERS = {
    "Authorization": f"Bearer {OPENROUTER_API_KEY}",
    "Content-Type": "application/json",
}

# Historial de conversación en memoria (lista de dicts)
conversation_history = []
history_lock = threading.Lock()

# Mensajes de fallback si la API falla
FALLBACK_REPLIES = [
    "Ay mijito, en este momento estoy un poco distraída. ¿Puedes repetir, por favor?",
    "Uy, se me cruzaron los cables. Intenta pedirlo otra vez, cariño.",
    "Estoy aquí para ayudarte, pero ahora no puedo responder bien. ¿Quieres que intente de nuevo?"
]


@app.route("/")
def index():
    # Se espera que tengas templates/index.html con la UI
    return render_template("index.html")


def build_messages(user_message: str):
    """
    Construye la lista de mensajes en formato chat (role/content) que OpenRouter espera.
    Incluye SYSTEM prompt y los últimos intercambios para contexto.
    """
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]

    with history_lock:
        # incluimos últimos mensajes usuario/assistant
        for pair in conversation_history[-MAX_HISTORY:]:
            messages.append({"role": "user", "content": pair.get("user", "")})
            messages.append({"role": "assistant", "content": pair.get("nona", "")})

    # mensaje actual del usuario
    messages.append({"role": "user", "content": user_message})
    return messages


def call_openrouter(messages, max_tokens=MAX_TOKENS, temperature=TEMPERATURE):
    """
    Llama a OpenRouter con reintentos para errores transitorios.
    Devuelve (success: bool, text_or_error: str).
    """
    payload = {
        "model": OPENROUTER_MODEL,
        "messages": messages,
        # parámetros opcionales (depende del modelo / router)
        "temperature": float(temperature),
        "max_tokens": int(max_tokens),
    }

    backoff = 1.0
    for attempt in range(1, RETRIES + 1):
        try:
            resp = requests.post(OPENROUTER_URL, headers=HEADERS, json=payload, timeout=TIMEOUT)
            status = resp.status_code

            # En caso de éxito parseamos
            if status == 200 or status == 201:
                data = resp.json()
                # OpenRouter suele devolver algo estilo OpenAI ChatCompletion
                # intentamos varias rutas seguras para extraer el texto
                try:
                    # forma moderna / expected:
                    text = data["choices"][0]["message"]["content"]
                except Exception:
                    # fallback a otros formatos
                    if isinstance(data, dict) and "output" in data:
                        # algunos endpoints usan 'output'
                        out = data["output"]
                        if isinstance(out, list):
                            text = out[0].get("content") if out else str(out)
                        else:
                            text = str(out)
                    else:
                        # último recurso: stringify
                        text = str(data)

                if isinstance(text, str):
                    return True, text.strip()
                else:
                    return True, str(text).strip()

            # Errores transitorios -> retry
            if status in (429, 500, 502, 503, 504):
                logging.warning("OpenRouter transient HTTP %s - intento %d/%d", status, attempt, RETRIES)
                time.sleep(backoff)
                backoff *= 2
                continue

            # Errores definitivos -> devolver mensaje
            return False, f"OpenRouter HTTP {status}: {resp.text}"

        except requests.exceptions.Timeout:
            logging.warning("Timeout contacting OpenRouter (attempt %d/%d)", attempt, RETRIES)
            time.sleep(backoff)
            backoff *= 2
            continue

        except requests.exceptions.RequestException as e:
            logging.exception("RequestException contacting OpenRouter")
            return False, f"Error de red: {str(e)}"

    # Si agotamos reintentos
    return False, "No se pudo contactar al servicio de OpenRouter tras varios intentos."


def safe_store(user_msg: str, nona_reply: str):
    """Almacena en historial con bloqueo."""
    with history_lock:
        conversation_history.append({"user": user_msg, "nona": nona_reply})
        # limitar tamaño total para evitar crecimiento indefinido
        if len(conversation_history) > 200:
            # mantenemos solo los últimos 200 intercambios
            del conversation_history[: len(conversation_history) - 200]


@app.route("/chat", methods=["POST"])
def chat():
    """
    Endpoint principal para la UI.
    Recibe JSON: { "message": "texto" }
    Devuelve JSON: { "reply": "texto" } o { "error": "..." }
    """
    try:
        data = request.get_json(silent=True) or {}
        user_msg = (data.get("message") or "").strip()

        if not user_msg:
            return jsonify({"error": "No se recibió ningún mensaje."}), 400

        # construir mensajes para OpenRouter
        messages = build_messages(user_msg)

        success, resp_text = call_openrouter(messages)

        if success:
            # limpieza básica de HTML/escapes si hubiera
            resp_text = html.unescape(resp_text).strip()
            safe_store(user_msg, resp_text)
            return jsonify({"reply": resp_text})

        # si hubo fallo en la llamada => usar fallback amable
        logging.error("OpenRouter call failed: %s", resp_text)
        # escogemos respuesta fallback (rotativa)
        fallback = FALLBACK_REPLIES[len(conversation_history) % len(FALLBACK_REPLIES)]
        # no almacenar fallback como respuesta real del modelo (opcional: sí almacenarla)
        safe_store(user_msg, fallback)
        return jsonify({"reply": fallback, "warning": resp_text}), 200

    except Exception as e:
        logging.exception("Unexpected error in /chat")
        return jsonify({"error": f"Error interno: {str(e)}"}), 500


if __name__ == "__main__":
    # nivel de logging
    logging.basicConfig(level=logging.INFO)
    app.run(host="0.0.0.0", port=7860, debug=True)


