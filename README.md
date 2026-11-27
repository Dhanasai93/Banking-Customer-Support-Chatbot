# POC 1 – Banking Customer Support Chatbot

A simple chatbot for "Demo Bank" built with **LangGraph + Groq**.
It answers customer questions from a **PDF document** (RAG) and remembers
the conversation, so follow-up questions work.

```
Customer: What is a savings account?
AI:       A savings account lets you deposit money safely and earn interest (3.0% per year)...
Customer: What is the minimum balance?
AI:       For a Regular Savings account: Rs 5,000 (metro/urban), Rs 2,500 (semi-urban)...
```

---

## Files

| File | What it is |
|---|---|
| `banking_chatbot.py` | The chatbot code |
| `bank_faq.pdf` | The bank's FAQ as a PDF – the bot answers only from this (sample data) |
| `requirements.txt` | Python packages needed |
| `README.md` | This guide |

Keep all files in the **same folder**.

---

## How it works

Every customer message goes through 3 steps:

```
START → rewrite → search → answer → END
```

| Step | What it does | Example |
|---|---|---|
| **rewrite** | Uses the chat history to make the question complete | "What is the minimum balance?" → "What is the minimum balance for a savings account?" |
| **search** | Finds the 3 best matching chunks of the PDF (BM25 keyword search) | Finds the "Savings Account" text |
| **answer** | The LLM answers using only those chunks | "Rs 5,000 in metro branches..." |

**Memory:** `MemorySaver` saves the chat after every turn. The `thread_id`
is the conversation ID – same ID = same memory.

### Code steps (as marked in `banking_chatbot.py`)

| Code step | Meaning |
|---|---|
| STEP 1 | Connect to the Groq LLM |
| STEP 2 | Read the PDF, split it into chunks, make it searchable |
| STEP 3 | The state – what the graph keeps: messages, question, context |
| STEP 4 | The three functions: `rewrite`, `search`, `answer` |
| STEP 5 | Connect them into a graph and add memory |
| STEP 6 | Chat loop in the terminal |

### How the PDF is read (STEP 2)

```
bank_faq.pdf → pypdf → text → text splitter → small chunks → BM25 search
```

1. **PdfReader (pypdf)** reads all the text from the PDF.
2. **RecursiveCharacterTextSplitter** cuts the pages into chunks of about 1000 characters.
   Chunks overlap by 150 characters so a sentence is not lost at a cut.
3. **BM25Okapi (rank_bm25)** indexes the chunks so the bot can search them by keywords.

When the program starts, it prints how many pages and chunks it loaded.

### Using your own PDF
- Put the PDF in this folder and change `PDF_FILE = "bank_faq.pdf"` in STEP 2.
- The PDF must contain real text (you can select text in it). A scanned PDF
  (just images of pages) gives no text and needs OCR first.
- Bigger documents: try `chunk_size=500` and `retriever.k = 4` for more precise answers.

---

## How to run in VS Code (Windows)

### 1. Open the folder
- VS Code → **File → Open Folder** → choose this folder.
- Install the **Python** extension by Microsoft (Ctrl+Shift+X) if you don't have it.

### 2. Open a terminal
**Terminal → New Terminal**, then check Python:
```powershell
python --version
```
No version shown? Install Python from the **Microsoft Store** (no admin rights needed) and restart VS Code.

### 3. Create and activate a virtual environment
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```
You should see `(.venv)` at the start of the line.

If you get an "execution policy" error, run this first (only for this window):
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
```
Then: **Ctrl+Shift+P → Python: Select Interpreter →** pick the `.venv` one.

### 4. Check pip uses Lilly Artifactory
Public PyPI is not allowed on Lilly machines.
```powershell
python -m pip config list
```
You should see `global.index-url=...elilillyco.jfrog.io...`.
If not, set it up first: https://dev.lilly.com/docs/platforms-and-tools/artifactory

### 5. Install packages
```powershell
pip install -r requirements.txt
```

### 6. Set the Groq API key
Get a key at https://console.groq.com/keys, then:
```powershell
$env:GROQ_API_KEY = "paste-your-key-here"
```
This lasts until the terminal closes. For a permanent key: `setx GROQ_API_KEY "your-key"`, then restart VS Code.
Never put the key inside the code.

### 7. Run
```powershell
python banking_chatbot.py
```
Try:
```
What is a savings account?
What is the minimum balance?
And for a current account?
What happens if I pay my credit card bill late?
exit
```

### Next time
```powershell
.venv\Scripts\Activate.ps1
$env:GROQ_API_KEY = "your-key"      # skip if you used setx
python banking_chatbot.py
```

---

## Common errors

| Error | Fix |
|---|---|
| `FileNotFoundError: bank_faq.pdf` | Terminal is not in the project folder – `cd` into it |
| `ModuleNotFoundError` | Virtual environment not active – run `.venv\Scripts\Activate.ps1` |
| `pip install` hangs / times out | pip is not pointed at Artifactory – see step 4 |
| 401 during `pip install` | Artifactory token wrong/expired, or `@` in email not written as `%40` |
| `SSL: CERTIFICATE_VERIFY_FAILED` | Company network inspects HTTPS traffic. The code uses `truststore` to trust the Windows certificates – make sure `pip install -r requirements.txt` was run |
| Groq authentication error | `GROQ_API_KEY` not set in this terminal – see step 6 |
| `Loaded ...: 0 chunks` or empty answers | The PDF is scanned (images only) – it has no text to read |
| `model ... decommissioned` or `404 model_not_found` | Groq retired the model or it needs a paid plan – change the name in STEP 1 to one listed for the Developer plan at https://console.groq.com/docs/models |

---

## Ideas to try next

1. Remove the `rewrite` step and ask a follow-up question – see why it is needed.
2. Use your own PDF – change `PDF_FILE` in STEP 2.
3. Swap BM25 for embeddings + a vector store (FAISS or Chroma) for meaning-based search.
4. Use a SQLite checkpointer so memory survives a restart.
5. Add a "human handoff" step for account-specific questions.

---

**Note:** `bank_faq.pdf` is made-up sample data. Groq is an external service and not
Lilly-approved, so do not put real customer data or Lilly data into this POC.