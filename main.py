"""Chạy: python main.py"""
import os

from dotenv import load_dotenv

from agent import Agent

HELP = "Lệnh: /claude, /openai (đổi AI), /reset (xóa trí nhớ), /exit (thoát)"


def main() -> None:
    load_dotenv()
    system_prompt = os.getenv("SYSTEM_PROMPT") or (
        "Bạn là trợ lý AI riêng của tôi. Trả lời thân thiện, rõ ràng, bằng tiếng Việt."
    )
    try:
        agent = Agent(os.getenv("PROVIDER") or "claude", system_prompt)
    except ValueError as error:
        print(error)
        return

    print(f"Đang dùng {agent.provider} ({agent.model}). {HELP}")
    while True:
        try:
            text = input("\nBạn: ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if not text:
            continue
        if text == "/exit":
            break
        if text == "/reset":
            agent.reset()
            print("Đã xóa lịch sử.")
            continue
        if text in ("/claude", "/openai"):
            try:
                agent = Agent(text[1:], system_prompt)
                print(f"Đã chuyển sang {agent.provider} ({agent.model}).")
            except ValueError as error:
                print(error)
            continue
        if text.startswith("/"):
            print(HELP)
            continue

        print("AI: ", end="", flush=True)
        try:
            for chunk in agent.chat(text):
                print(chunk, end="", flush=True)
            print()
        except KeyboardInterrupt:
            print("\n(Đã dừng)")
        except Exception as error:
            print(f"\nLỗi: {error}")


if __name__ == "__main__":
    main()
