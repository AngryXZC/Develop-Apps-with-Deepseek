"""5.1.5 嵌入。书上用 PyPDFLoader、OpenAIEmbeddings、FAISS 和 RetrievalQA。

DeepSeek 没有嵌入接口。页面和问题都用本机 BAAI/bge-m3。
向量放在 langchain-core 的 InMemoryVectorStore 里，这次进程结束就丢掉。
回答用 deepseek-flash，只根据检索到的那一页。密钥是 DEEPSEEK_API_CODE_KEY。

运行：
  conda activate ai_code
  python 第五章/rag_pdf.py
"""
import logging
import os
from pathlib import Path

from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings
from langchain_core.vectorstores import InMemoryVectorStore
from langchain_openai import ChatOpenAI
from pypdf import PdfReader
from sentence_transformers import SentenceTransformer

# 这份 PDF 用了特殊字体，不装 fontTools 时 pypdf 会刷大量警告。
logging.getLogger("pypdf").setLevel(logging.ERROR)

# 和第 3 章同一本指南。书上按当前目录找 ExplorersGuide.pdf，这里按项目里的实际位置找。
PDF_PATH = Path(__file__).resolve().parent.parent / "第三章" / "pdf" / "ExplorersGuide.pdf"
QUESTION = "What is Link's traditional outfit color?"


class BgeEmbeddings(Embeddings):
    """把文本交给本机 bge-m3。书上是 OpenAIEmbeddings，DeepSeek 没有嵌入接口。"""

    def __init__(self):
        self.model = SentenceTransformer("BAAI/bge-m3")

    def embed_documents(self, texts):
        # 归一化后，InMemoryVectorStore 的余弦相似度就是向量点积。
        vectors = self.model.encode(texts, normalize_embeddings=True)
        return [vector.tolist() for vector in vectors]

    def embed_query(self, text):
        # 问题和页面必须用同一个模型，两种向量不能混着比。
        vector = self.model.encode(text, normalize_embeddings=True)
        return vector.tolist()


def load_pages(pdf_path):
    """一页一条。书上的 PyPDFLoader.load_and_split 也是按页切开。"""
    reader = PdfReader(pdf_path)
    documents = []
    for index, page in enumerate(reader.pages):
        text = page.extract_text() or ""
        if not text.strip():
            continue
        # page 从 0 数，和书上 similarity_search 印出的 page: 35 同一套数法。
        documents.append(
            Document(
                page_content=text,
                metadata={"source": pdf_path.name, "page": index},
            )
        )
    return documents


def main():
    pages = load_pages(PDF_PATH)
    print(f"读入 {len(pages)} 页：{PDF_PATH.name}")
    # 书上这里是 FAISS.from_documents。那要另装 faiss-cpu 和 langchain-community。
    # 43 页用字典加 NumPy 逐个算相似度就够。这个库在进程结束时丢掉，和书上说的 Faiss 一样不适合长期保存。
    store = InMemoryVectorStore.from_documents(pages, BgeEmbeddings())
    # k=1 对应书上的 similarity_search(q)[0]，只要最相似的一页。
    hit, score = store.similarity_search_with_score(QUESTION, k=1)[0]
    page_index = hit.metadata["page"]
    print(f"最相似的一页：第 {page_index} 页（从 0 数），PDF 第 {page_index + 1} 页，相似度 {score:.4f}")
    print(hit.page_content[:400].replace("\n", " "))
    print()

    # 书上的 RetrievalQA 做的就是这件事：把检索到的页和问题一起交给模型。
    # 关掉思考，返回的就是正文。
    llm = ChatOpenAI(
        model="deepseek-flash",
        api_key=os.environ["DEEPSEEK_API_CODE_KEY"],
        base_url="https://api.deepseek.com",
        extra_body={"thinking": {"type": "disabled"}},
    )
    reply = llm.invoke(
        [
            {
                "role": "user",
                "content": (
                    "Answer the question using only the page. "
                    f"Question: {QUESTION}\n\nPage:\n{hit.page_content}"
                ),
            }
        ]
    )
    print(reply.content)


if __name__ == "__main__":
    main()
