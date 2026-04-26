# 视频审核系统 (Video Review System)

基于 DeepSeek-OCR 的 Web 端视频审核系统。输入短视频，输出"通过审核"或"未通过审核"结果及原因。

## 当前版本 (V1) — OCR 画面文字审核

上传短视频 → 自动抽帧 → OCR 识别画面文字 → 规则预检 + LLM 判断 → 返回审核结果

## 未来版本 (V2) — 画面 + 语音一致性审核

加上 ASR（语音转文字）能力，实现画面文字、字幕、口播三者的一致性审核。

## 技术栈

FastAPI + HTMX + Tailwind CSS + DeepSeek-OCR + DeepSeek LLM

## 项目结构

详见 [CLAUDE.md](./CLAUDE.md)

