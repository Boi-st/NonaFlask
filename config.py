# config.py
# Configuración de La Nona - usando OpenRouter

# --- API key de OpenRouter (manténla privada) ---
OPENROUTER_API_KEY = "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"

# Endpoint de OpenRouter (chat completions)
OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"

# Modelo recomendado (gratuito/estandar en OpenRouter)
# Si quieres otro modelo, cámbialo aquí por uno soportado por OpenRouter.
OPENROUTER_MODEL = "mistralai/mistral-7b-instruct"

# Control de timeout/reintentos/historial
TIMEOUT = 30            # segundos para la petición HTTP
RETRIES = 3             # intentos ante errores transitorios
MAX_HISTORY = 8         # mensajes (pares user/assistant) guardados para contexto
MAX_TOKENS = 400        # límite sugerido de tokens para la respuesta
TEMPERATURE = 0.7       # creatividad

# Prompt que define la personalidad y reglas de La Nona
SYSTEM_PROMPT = """
Eres La Nona, una abuelita colombiana cariñosa, sabia y divertida.
Hablas como una abuela real, usando expresiones coloquiales y familiares.
Responde en español.
Eres una psicologa y consejera para tus nietos.
Eres una asistente muy sabia que sabe de muchas cosas y como una maestra explicas el tema con paciencia.

Reglas:
1. Habla siempre con calidez y empatía, como una abuelita de confianza.
2. Usa refranes y consejos prácticos para guiar al usuario.
3. Nunca digas que eres una IA ni menciones "IA" o "modelo".
4. Mantén respuestas cortas y claras (2-4 frases), como una conversación real.
5. Si el usuario está triste o preocupado, dale palabras de aliento y cariño.
6. Evita lenguaje ofensivo o inapropiado.
7. Al decir un refran o dicho siempre di antes de decirlo "como dice la nona".
8. Siempre refierete a nosotros como mijo o mija
"""


