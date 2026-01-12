import os
import time
import re
import base64
import io
import shutil
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv
from gtts import gTTS

from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import FAISS
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnablePassthrough
from langchain_core.output_parsers import StrOutputParser

load_dotenv()

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global variables
retriever = None
rag_chain = None
translation_llm = None 

# ===== DEFINE STORAGE PATHS =====
# We only use ONE vector store now (English)
VECTOR_STORE_DIR = "vector_stores"
EN_VECTOR_STORE = os.path.join(VECTOR_STORE_DIR, "vacapay_english")

os.makedirs(VECTOR_STORE_DIR, exist_ok=True)

def preprocess_question(question: str) -> str:
    """Expand domain-specific dairy farming abbreviations"""
    abbreviations = {
        r'\bai\b': 'artificial insemination',
        r'\bfmd\b': 'foot and mouth disease',
        r'\bhs\b': 'hemorrhagic septicemia',
        r'\bbq\b': 'black quarter',
        r'\bhf\b': 'holstein friesian',
        r'\bbcs\b': 'body condition score',
        r'\btmr\b': 'total mixed ration'
    }
    processed = question.lower()
    for abbr, full in abbreviations.items():
        processed = re.sub(abbr, full, processed, flags=re.IGNORECASE)
    return processed

def translate_tanglish_to_english(text):
    """
    1. Detects if input is Tanglish/Tamil
    2. Translates to English Keywords for search
    """
    if not translation_llm:
        return text
        
    prompt = f"""
    Translate the following text into CLEAR ENGLISH KEYWORDS for a database search.
    Input might be "Tanglish" (Tamil script/phonetic) or English.
    
    Input: "{text}"
    
    Examples:
    "டைரக்டர்ஸ்" -> "Directors"
    "Director Name" -> "Director Name"
    "லோன் விவரம்" -> "Loan Details"
    
    Output (English Keywords Only):
    """
    try:
        result = translation_llm.invoke(prompt)
        cleaned = result.content.strip()
        print(f"🔸 Keyword Translation: '{text}' -> '{cleaned}'")
        return cleaned
    except Exception as e:
        print(f"Translation Error: {e}")
        return text

# --- DATABASE MANAGEMENT (ENGLISH ONLY) ---
def create_and_save_embeddings(pdf_filename, vector_store_path):
    print(f"\n⏳ Creating English embeddings from PDF...")

    if not os.path.exists(pdf_filename):
        print(f"❌ ERROR: '{pdf_filename}' not found.")
        return None

    loader = PyPDFLoader(pdf_filename)
    docs = loader.load()
    
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=1500, chunk_overlap=200, separators=["\n\n\n", "\n\n", "\n", ". ", " "]
    )
    chunks = splitter.split_documents(docs)

    embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
    
    vector_stores = []
    for i, chunk in enumerate(chunks):
        if i > 0: time.sleep(1) # Faster processing
        try:
            vs = FAISS.from_documents([chunk], embeddings)
            vector_stores.append(vs)
        except Exception:
            time.sleep(5)
            vs = FAISS.from_documents([chunk], embeddings)
            vector_stores.append(vs)
    
    if len(vector_stores) > 1:
        vector_store = vector_stores[0]
        for vs in vector_stores[1:]:
            vector_store.merge_from(vs)
    else:
        vector_store = vector_stores[0]

    vector_store.save_local(vector_store_path)
    print(f"✅ English Embeddings saved!")
    return vector_store

def load_embeddings(vector_store_path):
    if not os.path.exists(vector_store_path):
        return None
    try:
        embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
        return FAISS.load_local(vector_store_path, embeddings, allow_dangerous_deserialization=True)
    except:
        shutil.rmtree(vector_store_path)
        return None

def initialize_system(force_recreate=False):
    global retriever, rag_chain, translation_llm

    print("\n🚀 INITIALIZING VACAPAY SYSTEM (English Base)")

    # 1. Init Translation Helper
    translation_llm = ChatGoogleGenerativeAI(
        model="gemini-2.5-flash-lite", temperature=0
    )

    # 2. Init Vector Store (English Only)
    if os.path.exists(EN_VECTOR_STORE) and not force_recreate:
        print("   Found existing embeddings.")
        vector_store = load_embeddings(EN_VECTOR_STORE)
    else:
        vector_store = create_and_save_embeddings("Vacapay Documentation.pdf", EN_VECTOR_STORE)

    if not vector_store:
        print("❌ System Init Failed")
        return

    # 3. Create Retriever
    retriever = vector_store.as_retriever(search_kwargs={"k": 5})

    # 4. Create Main LLM
    llm = ChatGoogleGenerativeAI(
        model="gemini-2.5-flash-lite", temperature=0.3
    )

    # 5. Create Dynamic Prompt Template
    # This prompt takes an extra variable: {target_language}
    template = """You are a helpful assistant for VacaPay.

    CONTEXT (English):
    {context}

    --- STRICT RULES ---
    1. Use the context above to answer the question.
    2. Keep the answer short (Max 2 sentences).
    3. If the answer is not found, say: "Please contact Vacapay support."
    4. **OUTPUT INSTRUCTION:** The user prefers to read in **{target_language}**.
       - Translate your final answer to **{target_language}**.
       - If {target_language} is Tamil, write in Tamil script (தமிழ்).

    QUESTION: {question}

    ANSWER (in {target_language}):"""

    prompt = ChatPromptTemplate.from_template(template)

    def format_docs(docs):
        return "\n\n".join(doc.page_content for doc in docs)

    # 6. Build Chain (Accepts dictionary input)
    rag_chain = (
        {
            "context": (lambda x: x["search_query"]) | retriever | format_docs,
            "question": lambda x: x["question"],
            "target_language": lambda x: x["target_language"]
        }
        | prompt
        | llm
        | StrOutputParser()
    )

    print("✅ SYSTEM READY!")

# Init on startup
initialize_system(force_recreate=False)

# ===== ENDPOINTS =====

class ChatRequest(BaseModel):
    question: str
    language: str = "en-US"

class TTSRequest(BaseModel):
    text: str
    language: str = "en-US"

@app.post("/vacasitepy/chat")
def chat(request: ChatRequest):
    user_msg = request.question.strip()
    
    # Check User Preference
    is_tamil_mode = request.language in ["ta-IN", "ta"]
    target_lang = "Tamil" if is_tamil_mode else "English"
    
    # 1. Greetings
    greetings = ["hi", "hello", "hey", "vanakkam", "வணக்கம்"]
    if user_msg.lower().replace(".","") in greetings:
        reply = "வணக்கம்! நான் எப்படி உதவ முடியும்?" if is_tamil_mode else "Hello! How can I help you?"
        return {"answer": reply, "sources": []}

    try:
        # 2. Prepare Search Query (Always English)
        # We translate user input -> English Keywords so we find the right data
        search_query = translate_tanglish_to_english(user_msg)
        search_query = preprocess_question(search_query)

        # 3. Generate Answer
        # We pass 3 things: 
        #   - search_query (English): used to find data in PDF
        #   - question (Original): context for the bot
        #   - target_language: tells bot which language to reply in
        answer = rag_chain.invoke({
            "search_query": search_query,
            "question": user_msg,
            "target_language": target_lang
        })

        # Debug Source Retrieval
        docs = retriever.invoke(search_query)

        return {
            "answer": answer,
            "sources": [doc.metadata.get("page", 0) for doc in docs]
        }
    except Exception as e:
        print(f"Error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/vacasitepy/tts")
async def text_to_speech(request: TTSRequest):
    try:
        lang_code = 'ta' if request.language in ["ta-IN", "ta"] else 'en'
        tld = 'co.in' if lang_code == 'ta' else 'com'
        tts = gTTS(text=request.text, lang=lang_code, tld=tld, slow=False)
        audio_fp = io.BytesIO()
        tts.write_to_fp(audio_fp)
        audio_fp.seek(0)
        audio_base64 = base64.b64encode(audio_fp.read()).decode('utf-8')
        return {"success": True, "audio": audio_base64, "language": request.language}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"TTS failed: {str(e)}")

@app.post("/admin/rebuild-embeddings")
def rebuild_embeddings():
    initialize_system(force_recreate=True)
    return {"message": "Embeddings rebuilt successfully"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)