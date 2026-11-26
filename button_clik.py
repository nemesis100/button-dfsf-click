import discum
import os
import dotenv
import threading

dotenv.load_dotenv()

channel = os.getenv('channel')
configured_tokens = os.getenv('BOT_TOKENS', '')
tokens = [
    token.strip()
    for token in configured_tokens.replace(',', '\n').splitlines()
    if token.strip()
]
if not tokens and os.getenv('krypter'):
    tokens = [os.getenv('krypter').strip()]
discumLog = False

if not channel or not tokens:
    raise RuntimeError("Set the channel and BOT_TOKENS (or legacy krypter) environment variable before starting")

def feature_enabled(name, default=True):
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {'1', 'true', 'yes', 'on'}

button_clicking_enabled = feature_enabled('KAKERA_BUTTON_CLICKING_ENABLED')
button_name_substring = os.getenv(
    'KAKERA_BUTTON_NAME_SUBSTRING',
    'kakera',
).strip().casefold()

def click_kakera_button(message, bot, clicked_buttons, button_lock):
    if not button_clicking_enabled or str(message.get('channel_id', '')) != str(channel):
        return

    message_id = message.get('id')
    application_id = message.get('application_id') or message.get('author', {}).get('id')
    author = message.get('author') or {}
    if not author.get('bot') and not application_id:
        print(f"Skipping button click on message={message_id}: no bot/application metadata")
        return
    if not message_id or not application_id:
        print(
            f"Skipping button click on message={message_id}: "
            f"missing message_id or application_id"
        )
        return

    for row in message.get('components', []):
        for component in row.get('components', []):
            emoji_data = component.get('emoji') or {}
            emoji_name = str(emoji_data.get('name') or '')
            if component.get('type') != 2 or component.get('disabled'):
                continue

            print(
                f"Component button: message={message_id} "
                f"name={emoji_name!r} id={emoji_data.get('id')!r}"
            )
            if button_name_substring and button_name_substring not in emoji_name.casefold():
                continue

            custom_id = component.get('custom_id')
            if not custom_id:
                print(f"Skipping kakera button on message={message_id}: missing custom_id")
                continue

            key = (str(message_id), custom_id)
            with button_lock:
                if key in clicked_buttons:
                    continue
                clicked_buttons.add(key)

            try:
                response = bot.click(
                    str(application_id),
                    str(channel),
                    str(message_id),
                    message.get('flags', 0),
                    guildID=message.get('guild_id'),
                    data={"component_type": 2, "custom_id": custom_id},
                    sessionID="random",
                )
                status_code = getattr(response, 'status_code', 'unknown')
                if getattr(response, 'ok', False):
                    print(
                        f"Clicked kakera button on message={message_id} "
                        f"(HTTP {status_code})"
                    )
                else:
                    with button_lock:
                        clicked_buttons.discard(key)
                    print(
                        f"Kakera button click failed on message={message_id} "
                        f"(HTTP {status_code})"
                    )
            except Exception as error:
                with button_lock:
                    clicked_buttons.discard(key)
                print(f"Could not click kakera button on message={message_id}: {error}")


def create_bot(token):
    bot = discum.Client(token=token, log=discumLog)
    clicked_buttons = set()
    button_lock = threading.Lock()

    @bot.gateway.command
    def handle_message(response):
        raw = getattr(response, 'raw', response)
        if raw.get('t') in ('MESSAGE_CREATE', 'MESSAGE_UPDATE'):
            click_kakera_button(raw.get('d', {}), bot, clicked_buttons, button_lock)

    return bot


bots = [create_bot(token) for token in tokens]

if button_clicking_enabled:
    print(f"Kakera button clicking enabled for {len(bots)} bot(s)")
else:
    print("Kakera button clicking disabled")

for index, bot in enumerate(bots, start=1):
    threading.Thread(
        target=bot.gateway.run,
        kwargs={'auto_reconnect': True},
        name=f"discord-bot-{index}",
        daemon=True,
    ).start()

print("Listening for button messages; press Ctrl+C to stop.")
try:
    threading.Event().wait()
except KeyboardInterrupt:
    print("Stopping bot listeners")
    for bot in bots:
        bot.gateway.close()
