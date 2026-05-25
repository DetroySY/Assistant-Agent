"""
个人知识库 - 基于 Chroma + Embedding
支持：个人知识存储 + 文档上传 RAG
"""
import os
from pathlib import Path
from typing import List, Dict, Any, Optional
from dotenv import load_dotenv
load_dotenv()

from langchain_community.document_loaders import (
    TextLoader,
    PDFPlumberLoader,
    Docx2txtLoader,
    DirectoryLoader,
)
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_chroma import Chroma
from langchain_openai import OpenAIEmbeddings

EMBEDDING_MODEL = "Qwen/Qwen3-Embedding-0.6B"


class KnowledgeBase:
    def __init__(self, persist_dir="./chroma_db"):
        self.persist_dir = persist_dir
        self.embeddings = OpenAIEmbeddings(
            model=EMBEDDING_MODEL,
            base_url="https://api.siliconflow.cn/v1",
            api_key=os.getenv("SILICONFLOW_API_KEY")
        )
        self.vectorstore = None
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=500,
            chunk_overlap=50,
            separators=["\n\n", "\n", "。", ".", " ", ""]
        )
        self._load_or_create()

    def _load_or_create(self):
        """加载已有知识库或创建新的"""
        if os.path.exists(self.persist_dir):
            self.vectorstore = Chroma(
                persist_directory=self.persist_dir,
                embedding_function=self.embeddings
            )
            count = self.vectorstore._collection.count()
            print(f"已加载知识库: {count} 条文档")
        else:
            print("知识库为空")

    # ============ 文档上传相关 ============

    def load_document(self, file_path: str) -> List:
        """根据文件类型加载文档"""
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"文件不存在: {file_path}")

        suffix = path.suffix.lower()
        if suffix == ".pdf":
            loader = PDFPlumberLoader(file_path)
        elif suffix in [".doc", ".docx"]:
            loader = Docx2txtLoader(file_path)
        elif suffix in [".txt", ".md"]:
            loader = TextLoader(file_path, encoding="utf-8")
        else:
            raise ValueError(f"不支持的文件类型: {suffix}")

        docs = loader.load()
        splits = self.text_splitter.split_documents(docs)
        return splits

    def add_documents(self, file_paths: List[str]) -> int:
        """添加文档到知识库"""
        all_splits = []
        for file_path in file_paths:
            splits = self.load_document(file_path)
            all_splits.extend(splits)

        if not all_splits:
            return 0

        if self.vectorstore is None:
            self.vectorstore = Chroma.from_documents(
                documents=all_splits,
                embedding=self.embeddings,
                persist_directory=self.persist_dir
            )
        else:
            self.vectorstore.add_documents(all_splits)

        return len(all_splits)

    # ============ 个人知识相关 ============

    def add_texts(self, texts: List[str], metadatas: List[Dict] = None):
        """添加文本到知识库"""
        splits = self.text_splitter.create_documents(
            texts=texts,
            metadatas=metadatas
        )

        if self.vectorstore is None:
            self.vectorstore = Chroma.from_documents(
                documents=splits,
                embedding=self.embeddings,
                persist_directory=self.persist_dir
            )
        else:
            self.vectorstore.add_documents(splits)

    def learn(self, text: str, threshold: float = 0.85) -> str:
        """学习新知识：自动判断新增或更新"""
        if not text or not text.strip():
            return "学习内容为空"

        if self.vectorstore is not None:
            docs = self.vectorstore.similarity_search(text, k=3)
            for doc in docs:
                if hasattr(doc, 'page_content') and doc.page_content:
                    return self.update_by_content(doc.page_content, text)

        self.add_texts([text])
        return f"已学习: {text[:50]}{'...' if len(text) > 50 else ''}"

    def update_by_content(self, old_content: str, new_content: str) -> str:
        """根据旧内容更新"""
        try:
            collection = self.vectorstore._collection
            all_data = collection.get(include=["documents", "metadatas"])
            for i, doc in enumerate(all_data.get("documents", [])):
                if doc == old_content:
                    collection.delete(ids=[all_data["ids"][i]])
                    self.add_texts([new_content])
                    return f"已更新: {old_content[:30]}... -> {new_content[:50]}..."

            self.add_texts([new_content])
            return f"已添加: {new_content[:50]}..."
        except Exception as e:
            self.add_texts([new_content])
            return f"添加失败已追加: {new_content[:50]}..."

    # ============ 检索相关 ============

    def search(self, query: str, k: int = 5) -> List[str]:
        """搜索知识库"""
        if self.vectorstore is None:
            return []
        docs = self.vectorstore.similarity_search(query, k=k)
        return [doc.page_content for doc in docs]

    def get_stats(self) -> Dict[str, Any]:
        """获取统计信息"""
        if self.vectorstore is None:
            return {"doc_count": 0, "status": "empty"}
        return {
            "doc_count": self.vectorstore._collection.count(),
            "status": "ready"
        }
