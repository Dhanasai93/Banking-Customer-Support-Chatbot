# POC 1: Banking Customer Support Chatbot
# LangGraph + RAG (answers from a PDF) + memory (remembers the chat)

import re

import truststore
truststore.inject_into_ssl()   # use the Windows certificate store (fixes SSL errors on the company network)

from pypdf import PdfReader
from rank_bm25 import BM25Okapi
from langchain.chat_models import init_chat_model
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import START, END, MessagesState, StateGraph


# ---------- STEP 1: The LLM (Groq) ----------
# Needs the GROQ_API_KEY environment variable.
# Model list: https://console.groq.com/docs/models
llm = init_chat_model("groq:openai/gpt-oss-120b", temperature=0)


# ---------- STEP 2: Read the PDF and make it searchable ----------
PDF_FILE = "bank_faq.pdf"                      # change this to use your own PDF

# 2a. Read all the text from the PDF
reader = PdfReader(PDF_FILE)
pdf_text = "\n".join(page.extract_text() for page in reader.pages)

# 2b. Cut the text into small chunks
splitter = RecursiveCharacterTextSplitter(
    chunk_size=1000,                           # each chunk is about 1000 characters
    chunk_overlap=150,                         # chunks share 150 characters so no sentence is cut off
)
chunks = splitter.split_text(pdf_text)         # a list of text pieces


# 2c. Build a keyword search (BM25) over the chunks
def words(text):
    """'What is the Minimum balance?' -> ['what', 'is', 'the', 'minimum', 'balance']"""
    return re.findall(r"\w+", text.lower())


bm25 = BM25Okapi([words(chunk) for chunk in chunks])

print(f"Loaded {PDF_FILE}: {len(reader.pages)} pages -> {len(chunks)} chunks")


# ---------- STEP 3: What the graph remembers ----------
class ChatState(MessagesState):               # MessagesState already has "messages"
    question: str                             # full question after rewrite
    context: str                              # PDF text found by the search


# ---------- STEP 4: The three steps (nodes) ----------
def rewrite(state):
    """Turn a follow-up like 'What is the minimum balance?' into a full question."""
    prompt = (
        "Rewrite the customer's last question so it makes sense on its own, "
        "using the chat history. Return only the question."
    )
    result = llm.invoke([SystemMessage(content=prompt)] + state["messages"])
    return {"question": result.content}


def search(state):
    """Find the PDF chunks that match the question."""
    best_chunks = bm25.get_top_n(words(state["question"]), chunks, n=3)   # 3 best matches
    context = "\n\n".join(best_chunks)
    return {"context": context}


def answer(state):
    """Answer using ONLY the PDF chunks we found."""
    prompt = (
        "You are a helpful Demo Bank support assistant. "
        "Answer only from the bank document below. If the answer is not there, say so "
        "and suggest calling the helpline. Never ask for a PIN, OTP or password.\n\n"
        f"Bank document:\n{state['context']}"
    )
    result = llm.invoke([SystemMessage(content=prompt)] + state["messages"])
    return {"messages": [result]}             # added to the chat history


# ---------- STEP 5: Connect the steps into a graph ----------
graph = StateGraph(ChatState)
graph.add_node("rewrite", rewrite)
graph.add_node("search", search)
graph.add_node("answer", answer)

graph.add_edge(START, "rewrite")
graph.add_edge("rewrite", "search")
graph.add_edge("search", "answer")
graph.add_edge("answer", END)

app = graph.compile(checkpointer=MemorySaver())   # MemorySaver = chat memory


# ---------- STEP 6: Chat in the terminal ----------
config = {"configurable": {"thread_id": "customer-1"}}   # one ID = one conversation

print("Demo Bank assistant (type 'exit' to quit)")
while True:
    user_input = input("\nCustomer: ")
    if user_input.lower() == "exit":
        break

    result = app.invoke({"messages": [HumanMessage(content=user_input)]}, config)
    print("  (searched for:", result["question"], ")")
    print("AI:", result["messages"][-1].content)