"""
BrainBot - 个人知识管理助手
功能：文档上传 + 个人知识库 + 联网搜索
"""
import sys
import os

# Windows 编码修复
if sys.platform == 'win32':
    import codecs
    sys.stdout = codecs.getwriter('utf-8')(sys.stdout.buffer, 'strict')
    sys.stdin = codecs.getreader('utf-8')(sys.stdin.buffer, 'strict')

def get_resource_path(relative_path):
    if getattr(sys, 'frozen', False):
        base_path = sys._MEIPASS
    else:
        base_path = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base_path, relative_path)

# 加载 .env
env_path = get_resource_path('.env')
if os.path.exists(env_path):
    from dotenv import load_dotenv
    load_dotenv(env_path)

from langchain_community.tools import TavilySearchResults
from langchain_openai import ChatOpenAI
from langchain_core.tools import Tool

print("=" * 50)
print("BrainBot 个人知识管理助手")
print("=" * 50)

# 检查 API Key
api_key = os.getenv("SILICONFLOW_API_KEY")
tavily_key = os.getenv("TAVILY_API_KEY")

if not api_key:
    print("⚠️ 未配置 SILICONFLOW_API_KEY，部分功能不可用")
    print("   请创建 .env 文件填入 API Key")
    print("   申请地址: https://cloud.siliconflow.cn/")
    print()

# 初始化 LLM
llm = None
if api_key:
    llm = ChatOpenAI(
        model="Qwen/Qwen2.5-7B-Instruct",
        base_url="https://api.siliconflow.cn/v1",
        api_key=api_key,
    )

# 初始化搜索工具
search_tool = None
if tavily_key:
    search_tool = TavilySearchResults(max_results=3)

# 知识库（延迟初始化）
kb = None

def get_kb():
    global kb
    if kb is None:
        from knowledge_base import KnowledgeBase
        kb = KnowledgeBase(persist_dir=get_resource_path("chroma_db"))

        # 添加默认个人知识
        if kb.vectorstore is None or kb.vectorstore._collection.count() == 0:
            print("初始化默认知识...")
            kb.add_texts([
                "我的名字叫BrainBot，是一个AI助手。",
                "我擅长回答问题、搜索信息和管理知识。",
                "我可以帮助你：回答问题、上传文档、学习新知识。",
            ])
    return kb

def search_knowledgebase(query: str) -> str:
    """搜索个人知识库"""
    k = get_kb()
    results = k.search(query, k=3)
    if not results:
        return "知识库中没有相关信息"
    return "\n\n".join(results)

def learn_knowledge(text: str) -> str:
    """学习新知识"""
    if not text or not text.strip():
        return "学习内容不能为空"
    k = get_kb()
    return k.learn(text)

def add_document(file_path: str) -> str:
    """上传文档到知识库"""
    try:
        k = get_kb()
        count = k.add_documents([file_path])
        return f"已添加 {count} 个文档片段"
    except Exception as e:
        return f"添加失败: {str(e)}"

# 工具列表
kb_search = Tool.from_function(
    func=search_knowledgebase,
    name="knowledge_search",
    description="搜索个人知识库中存储的信息，用于回答关于用户个人或已学习知识的问题。"
)

kb_learn = Tool.from_function(
    func=learn_knowledge,
    name="knowledge_learn",
    description="当用户说'记住'、'学习'、'更新信息'时使用，将新知识添加到个人知识库。"
)

# 关键词判断
personal_keywords = ["我", "你", "名字", "我的", "是谁", "爱好", "喜欢", "工作"]
search_keywords = ["天气", "新闻", "搜索", "现在", "今天", "最新"]
learn_keywords = ["记住", "学习", "更新", "请记", "以后要"]

def run_agent(query: str) -> str:
    """处理用户查询"""
    # 检查 API Key
    if not llm:
        return "⚠️ 请先在 .env 文件中配置 SILICONFLOW_API_KEY\n申请地址: https://cloud.siliconflow.cn/"

    # 判断查询类型
    is_personal = any(kw in query for kw in personal_keywords)
    is_search = any(kw in query for kw in search_keywords)
    is_learn = any(kw in query for kw in learn_keywords)

    # 学习模式
    if is_learn:
        result = learn_knowledge(query)
        return f"💡 {result}"

    # 个人问题 → 知识库
    if is_personal:
        kb_result = search_knowledgebase(query)
        if kb_result and "没有相关信息" not in kb_result:
            prompt = f"""根据以下知识库内容回答用户问题：
知识库：{kb_result}
问题：{query}
回答："""
        else:
            if search_tool:
                search_result = search_tool.invoke(query)
                prompt = f"根据搜索结果回答（用中文）：\n\n{search_result}\n\n问题：{query}"
            else:
                return "⚠️ 知识库为空，且未配置 Tavily API"
    # 搜索类问题 → 联网
    elif is_search:
        if search_tool:
            search_result = search_tool.invoke(query)
            prompt = f"根据搜索结果回答用户问题（用中文）：\n\n{search_result}\n\n问题：{query}"
        else:
            return "⚠️ 请先在 .env 文件中配置 TAVILY_API_KEY\n申请地址: https://tavily.com/"
    # 默认 → 知识库优先，fallback 联网
    else:
        kb_result = search_knowledgebase(query)
        if kb_result and "没有相关信息" not in kb_result:
            prompt = f"根据知识库回答：{kb_result}"
        else:
            if search_tool:
                search_result = search_tool.invoke(query)
                prompt = f"根据搜索结果回答：{search_result}"
            else:
                return "⚠️ 知识库为空，且未配置 Tavily API\n请上传文档或说'记住...'学习知识"

    response = llm.invoke(prompt)
    return response.content if hasattr(response, 'content') else str(response)


# ============ GUI 界面 ============

if __name__ == "__main__":
    import tkinter as tk
    from tkinter import filedialog, scrolledtext, messagebox

    root = tk.Tk()
    root.title("BrainBot - 个人知识管理助手")
    root.geometry("800x700")

    # 顶部标题
    tk.Label(root, text="🧠 BrainBot", font=("微软雅黑", 18, "bold")).pack(pady=10)
    tk.Label(root, text="文档上传 + 知识学习 + 联网搜索", font=("微软雅黑", 10)).pack()

    # 按钮区域
    btn_frame = tk.Frame(root)
    btn_frame.pack(pady=10)

    def upload_document():
        filepath = filedialog.askopenfilename(
            title="选择文档",
            filetypes=[("文档文件", "*.pdf *.docx *.doc *.txt *.md"), ("所有文件", "*.*")]
        )
        if filepath:
            result = add_document(filepath)
            output_text.insert(tk.END, f"\n📄 {result}\n")
            output_text.see(tk.END)

    def learn_mode():
        input_box.insert(0, "记住：")

    def show_stats():
        k = get_kb()
        stats = k.get_stats()
        output_text.insert(tk.END, f"\n📊 知识库状态：{stats}\n")
        output_text.see(tk.END)

    tk.Button(btn_frame, text="📤 上传文档", command=upload_document,
              font=("微软雅黑", 10), bg="#4CAF50", fg="white").pack(side=tk.LEFT, padx=5)
    tk.Button(btn_frame, text="💡 知识学习", command=learn_mode,
              font=("微软雅黑", 10), bg="#2196F3", fg="white").pack(side=tk.LEFT, padx=5)
    tk.Button(btn_frame, text="📊 统计信息", command=show_stats,
              font=("微软雅黑", 10), bg="#FF9800", fg="white").pack(side=tk.LEFT, padx=5)

    # 输入区域
    input_frame = tk.Frame(root)
    input_frame.pack(pady=10, padx=20, fill=tk.X)

    tk.Label(input_frame, text="请输入问题或说'记住...'学习新知识：").pack(anchor=tk.W)
    input_box = tk.Entry(input_frame, font=("微软雅黑", 12))
    input_box.pack(fill=tk.X, pady=5)

    def send_query():
        query = input_box.get().strip()
        if not query:
            messagebox.showwarning("提示", "请输入问题")
            return

        send_btn.config(state=tk.DISABLED)
        output_text.insert(tk.END, f"\n👤 你: {query}\n")
        output_text.see(tk.END)
        input_box.delete(0, tk.END)

        root.update()
        try:
            response = run_agent(query)
            output_text.insert(tk.END, f"\n🤖 BrainBot: {response}\n")
            output_text.see(tk.END)
        except Exception as e:
            output_text.insert(tk.END, f"\n❌ 错误: {str(e)}\n")
        finally:
            send_btn.config(state=tk.NORMAL)

    send_btn = tk.Button(input_frame, text="发送", command=send_query,
                         font=("微软雅黑", 11), bg="#4CAF50", fg="white", width=10)
    send_btn.pack(pady=5)

    # 输出区域
    output_frame = tk.Frame(root)
    output_frame.pack(pady=10, padx=20, fill=tk.BOTH, expand=True)

    output_text = scrolledtext.ScrolledText(output_frame, font=("微软雅黑", 11))
    output_text.pack(fill=tk.BOTH, expand=True)

    # 回车发送
    def on_enter(event):
        send_query()
    input_box.bind("<Return>", on_enter)

    # 初始化提示
    output_text.insert(tk.END, "=" * 50 + "\n")
    output_text.insert(tk.END, "🧠 BrainBot 已启动\n")
    output_text.insert(tk.END, "=" * 50 + "\n\n")
    output_text.insert(tk.END, "📌 使用说明：\n")
    output_text.insert(tk.END, "• 输入问题获取回答\n")
    output_text.insert(tk.END, "• 说'记住...'学习新知识\n")
    output_text.insert(tk.END, "• 点击'上传文档'添加PDF/Word到知识库\n")
    output_text.insert(tk.END, "• 新闻/天气类问题会自动联网搜索\n\n")

    root.mainloop()
