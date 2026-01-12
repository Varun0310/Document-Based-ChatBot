# 🐮 VacaPay - Document Based ChatBot

A full-stack AI chatbot designed for Dairy Farm Management. This bot uses **RAG (Retrieval-Augmented Generation)** to answer questions based on a specific PDF documentation ("VacaPay Documentation").

It supports **Tanglish (Tamil + English)** input, Voice interaction, and auto-switches between English and Tamil responses.

## 🚀 Features
- **RAG Architecture**: Answers strictly from the provided PDF documentation.
- **Tanglish Support**: Understands "Director" and "டைரக்டர்" (Tanglish) equally using AI translation.
- **Voice-First UI**: Users can speak their questions; the bot replies with text and audio.
- **Dual Language**: One-click toggle between **English** and **Tamil** modes.
- **Indian English Accent**: Uses `co.in` TTS for localized voice output.

## 🛠️ Tech Stack
### **Backend**
- **Framework**: FastAPI
- **AI/LLM**: Google Gemini 1.5 Flash (via LangChain)
- **Vector Database**: FAISS (Facebook AI Similarity Search)
- **PDF Processing**: PyPDF + RecursiveCharacterTextSplitter
- **Audio**: gTTS (Google Text-to-Speech)

### **Frontend**
- **Framework**: React + Vite
- **Styling**: Tailwind CSS
- **Animations**: Framer Motion
- **Voice**: React Speech Recognition

---

## ⚙️ Installation & Setup

### 1. Backend Setup
Navigate to the backend folder and install dependencies:
```bash
cd backend
python -m venv venv
.\venv\Scripts\activate
pip install fastapi uvicorn gtts python-dotenv langchain-community langchain-huggingface langchain-google-genai faiss-cpu pypdf