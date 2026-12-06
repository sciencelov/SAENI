"""The agent: system prompt, the tool loop, and the chat REPL (typed or spoken)."""
import commands
import config
import listen
import llm
import memory
import persona
import speech
import tools

# What the model is told at the start of every conversation.
SYSTEM = """{persona}
{voice_rule}
{notes_label}
{notes}"""


def build_system(voice):
    """Compose the system prompt: persona + (voice rules if speaking) + saved notes."""
    return {"role": "system", "content": SYSTEM.format(
        persona=persona.load(), voice_rule=config.VOICE_RULE if voice else "",
        notes_label=config.NOTES_LABEL, notes=memory.load())}


def answer(messages, on_sentence=None):
    """The whole agent in one loop. Returns the model's final text.

        1. send the conversation to the model
        2. if it asks for tools: run them, append the results, go to 1
        3. otherwise it has answered: done

    on_sentence: optional function called with each finished sentence while the model is still
    writing (used to start speaking early). `messages` is extended in place.
    """
    sentences = speech.SentenceBuffer()

    def on_token(t):
        print(t, end="", flush=True)                    # show text as it streams in
        if on_sentence:
            for s in sentences.feed(t):
                on_sentence(s)

    for _ in range(config.MAX_STEPS):                   # the cap prevents endless tool loops
        msg = llm.chat(messages, tools.schemas(), on_token=on_token)
        messages.append(msg)
        if on_sentence:
            for s in sentences.flush():                 # speak text that came before a tool call
                on_sentence(s)
        calls = msg.get("tool_calls")
        if not calls:
            print()
            return msg["content"]
        for c in calls:
            f = c["function"]
            print(f"\n[tool] {f['name']}")
            # The result goes back as a "tool" message; the next model call can use it.
            messages.append({"role": "tool", "tool_name": f["name"],
                             "content": tools.run(f["name"], f.get("arguments"))})
    print("\n(stopped: too many tool steps)")
    return ""


def chat(voice=False):
    """Interactive loop. Typed lines are commands or questions; in voice mode an empty line
    starts recording (Enter again to stop) and the transcription is treated like typed text."""
    speaker = None
    if voice:
        try:
            speaker = speech.Speaker()
        except RuntimeError as e:
            print(f"[voice off] {e}")
            voice = False
    history = []
    print(f"{config.NAME} - model: {config.MODEL}. /help for commands.")
    while True:
        try:
            line = input(f"{config.USER_LABEL} (Enter = talk) > " if voice else f"{config.USER_LABEL} > ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break

        if voice and not line:                           # push-to-talk
            try:
                line = listen.transcribe(listen.record())
            except RuntimeError as e:
                print(e)
                continue
            if not line:
                print("(heard nothing)")
                continue
            print(f"{config.USER_LABEL} said > {line}")  # shown so you can spot mis-heard words

        if not line:
            continue
        if line.startswith("/voice"):                    # switch voice on/off at runtime
            want = line.split()[1:] == ["on"]
            if want and speaker is None:
                try:
                    speaker = speech.Speaker()
                except RuntimeError as e:
                    print(f"[voice off] {e}")
                    want = False
            voice = want
            print("voice on" if voice else "voice off")
            continue
        handled = commands.handle(line)                  # /commands never reach the model
        if handled == "quit":
            break
        if handled or commands.natural(line):            # "remember that ..." never reaches it either
            continue

        history.append({"role": "user", "content": line})
        history = history[-config.MAX_HISTORY:]          # old messages are dropped to save RAM and time
        messages = [build_system(voice)] + history
        print(f"{config.NAME.lower()} > ", end="", flush=True)
        try:
            answer(messages, on_sentence=speaker.say if (voice and speaker) else None)
            history = messages[1:]                       # keep the new messages, drop the system prompt
            if voice and speaker:
                speaker.wait()                           # finish speaking before the next prompt
        except llm.LLMUnavailable as e:
            print(f"\n[model offline] {e}\nSlash commands still work (/help).")
            history.pop()                                # forget the question that got no answer
