"""
ai_client.py — Kết nối (không bắt buộc) với Claude để phản hồi lí do của học sinh.

- Có API key (st.secrets hoặc biến môi trường ANTHROPIC_API_KEY): AI thật đọc lí do HS viết,
  chẩn đoán lỗi, liên hệ kiến thức và đặt câu hỏi tái tư duy.
- Không có key, hoặc gọi API lỗi, hoặc mô hình từ chối: hàm trả về None và app tự dùng
  kịch bản soạn sẵn trong content_*.py. Như vậy app LUÔN chạy được, kể cả khi không tốn đồng nào.

Chỉ gửi bài tập TỰ SOẠN của demo lên API, không gửi dữ liệu của nhóm.
Không bao giờ ghi API key vào code: đặt trong .streamlit/secrets.toml (đã có trong .gitignore)
hoặc mục Secrets của Streamlit Community Cloud.
"""

import os

from pydantic import BaseModel, Field

DEFAULT_MODEL = "claude-opus-5-5"


class Feedback(BaseModel):
    """Phản hồi của gia sư khi HS giải thích vì sao mình làm như vậy."""
    feedback: str = Field(description="1-2 câu ghi nhận và phản hồi đúng vào lí do HS viết, không đưa đáp án")
    connect: str = Field(description="1-2 câu liên hệ với kiến thức đã học liên quan đến lỗi")
    question: str = Field(description="Một câu hỏi gợi mở để HS tự sửa, không đưa đáp án")
    diagnosis: str = Field(description="Mã lỗi ngắn theo schema (VD F6, P16, W) kèm 3-8 từ mô tả")


class Grade(BaseModel):
    """Chấm câu trả lời mở (bước đánh giá, thuyết phục)."""
    passed: bool = Field(description="True nếu câu trả lời nêu được ý chính")
    comment: str = Field(description="1-2 câu nhận xét cụ thể")
    question: str = Field(description="Nếu chưa đạt: một câu hỏi gợi mở; nếu đạt: chuỗi rỗng")


def _secret(name):
    """Đọc cấu hình từ st.secrets (khi chạy trên Streamlit) rồi tới biến môi trường."""
    try:
        import streamlit as st
        if name in st.secrets:
            return str(st.secrets[name])
    except Exception:
        pass  # chưa có secrets.toml: bỏ qua
    return os.environ.get(name)


def is_live():
    """True nếu đã cấu hình API key (có thể dùng AI thật)."""
    return bool(_secret("ANTHROPIC_API_KEY"))


def _client():
    import anthropic
    return anthropic.Anthropic(api_key=_secret("ANTHROPIC_API_KEY"), timeout=40, max_retries=1)


def _system(lang):
    ngon_ngu = "tiếng Việt, xưng cô/thầy và gọi học sinh là em" if lang == "vi" else "English, warm and simple"
    return (
        "You are a Socratic math tutor for Grade 8 students. Never give the final answer. "
        "Respond to what the student actually wrote, link the mistake to prior knowledge, "
        f"then ask one guiding question. Keep every field short. Write in {ngon_ngu}."
    )


def _ask(lang, prompt, schema):
    """Gọi Claude với đầu ra có cấu trúc. Trả về đối tượng Pydantic hoặc None nếu không dùng được."""
    if not is_live():
        return None
    try:
        resp = _client().messages.parse(
            model=_secret("CLAUDE_MODEL") or DEFAULT_MODEL,
            max_tokens=1500,
            system=_system(lang),
            output_config={"effort": "low"},  # phản hồi nhanh cho hội thoại ngắn
            messages=[{"role": "user", "content": prompt}],
            output_format=schema,
        )
        if resp.stop_reason == "refusal":
            return None  # mô hình từ chối: quay về kịch bản
        return resp.parsed_output
    except Exception:
        # Mất mạng, sai key, hết hạn mức…: demo vẫn chạy bằng kịch bản
        return None


def respond_to_reason(lang, problem, step, answer, reason, scripted):
    """AI đọc lí do HS viết khi làm sai và trả về Feedback (hoặc None)."""
    prompt = (
        f"Problem: {problem['text']}\nQuestion: {problem['ask']}\n"
        f"Current step: {step['question']}\n"
        f"Student's (wrong) answer: {answer}\n"
        f"Student explains their thinking: \"{reason}\"\n"
        f"Teacher's notes for this mistake (use as guidance, do not copy): "
        f"error code {scripted.get('code', 'U')}; knowledge: {scripted.get('link', '')}; "
        f"follow-up idea: {scripted.get('retry', '')}"
    )
    return _ask(lang, prompt, Feedback)


def grade_open(lang, problem, step, text):
    """AI chấm câu trả lời mở (hoặc None)."""
    prompt = (
        f"Problem: {problem['text']}\nStep: {step['question']}\n"
        f"Reference answer: {step['model_answer']}\n"
        f"Student's answer: \"{text}\"\n"
        "Decide whether the student's answer states the key idea of the reference answer "
        "(wording may differ). Be encouraging."
    )
    return _ask(lang, prompt, Grade)
