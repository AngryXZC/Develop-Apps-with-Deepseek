"""5.2.1 LlamaIndex 的十几行 RAG。书上是 pip install llamaindex，再读 data 目录。

PyPI 上的包名是 llama-index，当前是 0.14.26。不设 Settings 时，索引和回答都会去调 OpenAI。
DeepSeek 没有嵌入接口。嵌入用本机 BAAI/bge-m3，回答用 deepseek-flash。
密钥是 DEEPSEEK_API_CODE_KEY，不写进 .env。

运行：
  conda activate ai_code
  python -m pip install llama-index llama-index-embeddings-huggingface llama-index-readers-file
  python 第五章/llama_index_rag.py
"""
import logging
import os
from pathlib import Path

import tiktoken
from llama_index.core import Settings, SimpleDirectoryReader, VectorStoreIndex
from llama_index.core.base.llms.types import LLMMetadata
from llama_index.embeddings.huggingface import HuggingFaceEmbedding
from llama_index.llms.openai import OpenAI


class DeepSeek(OpenAI):
    """OpenAI 兼容客户端。这个类的元数据只认 OpenAI 模型名，deepseek-flash 不在名单里。"""

    @property
    def metadata(self) -> LLMMetadata:
        return LLMMetadata(
            context_window=8192,
            num_output=self.max_tokens or -1,
            is_chat_model=True,
            is_function_calling_model=False,
            model_name=self.model,
        )

    @property
    def _tokenizer(self):
        return tiktoken.get_encoding("cl100k_base")


logging.getLogger("pypdf").setLevel(logging.ERROR)

# 只读这一本。整个 pdf 目录里还有另一本，不能交给 SimpleDirectoryReader("data")。
# 0.14 的主包不含 PDF 阅读器。不另装 llama-index-readers-file 时，PDF 会被当成纯文本。
PDF_PATH = Path(__file__).resolve().parent.parent / "第三章" / "pdf" / "ExplorersGuide.pdf"
QUESTION = "What color is Link's outfit?"

# 必须在 from_documents 之前设置。否则默认嵌入是 OpenAI 的 ada，默认模型是 gpt-3.5-turbo。
# 不指定缓存时，LlamaIndex 会把模型下到自己的目录。本机第 3 章已经有 bge-m3，只读那份缓存。
# 默认会选到本机 GPU。这次嵌入停在显存拷贝上，所以指定 CPU。
# bge-m3 默认序列长度是 8192。按这个长度在 CPU 上嵌入很慢，收到和分块一样的 512。
Settings.chunk_size = 512
Settings.chunk_overlap = 50
Settings.embed_model = HuggingFaceEmbedding(
    model_name="BAAI/bge-m3",
    cache_folder=str(Path.home() / ".cache" / "huggingface" / "hub"),
    local_files_only=True,
    device="cpu",
    max_length=512,
    embed_batch_size=16,
)
Settings.llm = DeepSeek(
    model="deepseek-flash",
    api_key=os.environ["DEEPSEEK_API_CODE_KEY"],
    api_base="https://api.deepseek.com",
    additional_kwargs={"extra_body": {"thinking": {"type": "disabled"}}},
)

# 加载数据文件
documents = SimpleDirectoryReader(input_files=[str(PDF_PATH)]).load_data()
print(f"读入 {len(documents)} 页：{PDF_PATH.name}", flush=True)
# 向量只在这次进程里。要留下索引，得再调用 storage_context.persist。
index = VectorStoreIndex.from_documents(documents)
query_engine = index.as_query_engine(similarity_top_k=1)

if __name__ == "__main__":
    response = query_engine.query(QUESTION)
    for node in response.source_nodes:
        page = node.metadata.get("page_label", node.metadata.get("page"))
        print(f"命中页码标记 {page}，相似度 {node.score:.4f}")
    print(response)
