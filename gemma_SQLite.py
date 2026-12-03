# ============================================================
# ローカルLLM Chat（会話をSQLiteに保存する版）
#   Streamlit + Ollama + gemma3:4b で動くチャットアプリ
#   やりとりを history.db に時系列で保存する
#
# 起動方法（VS Codeのターミナルで実行）:
#   python -m streamlit run gemma_SQLite.py
# ============================================================

import sqlite3              
from pathlib import Path    #DBファイルのパスを決める用

import streamlit as st
import ollama


# ------------------------------------------------------------
# 設定：使うモデルと、LLMへの基本の指示（システムプロンプト）
# ------------------------------------------------------------
MODEL_NAME = "gemma3:4b"
SYSTEM_PROMPT = "あなたは親切なアシスタントです。どんな質問にも、必ず日本語で答えてください。"

# データベースファイルの場所
#DB_PATH = Path(__file__).parent / "history.db"
DB_PATH = Path(__file__).parent.parent / "Data_base" / "history.db"


# ------------------------------------------------------------
# 新規に表を作成（CREATE TABLE）
# ------------------------------------------------------------
def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT DEFAULT (datetime('now', 'localtime')),
                role TEXT,
                content TEXT
            )
        """)


# ------------------------------------------------------------
# 会話を1件保存する（INSERT）
# ------------------------------------------------------------
def save_message(role, content):
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            "INSERT INTO messages (role, content) VALUES (?, ?)",
            (role, content),
        )


# ------------------------------------------------------------
# 会話を時系列に読み出す（SELECT ... ORDER BY）
# ------------------------------------------------------------
def load_messages():
    with sqlite3.connect(DB_PATH) as conn:
        rows = conn.execute(
            "SELECT role, content FROM messages ORDER BY id"
        ).fetchall()
    return [{"role": role, "content": content} for role, content in rows]


# ------------------------------------------------------------
# ページの設定：ブラウザのタブ名と、画面の見出し
# ------------------------------------------------------------
st.set_page_config(page_title="ローカルLLM Chat")
st.title("ローカルLLM Chat "+MODEL_NAME)

# 追加：表がなければ作る
init_db()

# ------------------------------------------------------------
# 会話履歴の準備
#   初回は、データベースから過去の会話を読み込む
# ------------------------------------------------------------
if "messages" not in st.session_state:
    st.session_state.messages = load_messages()


# ------------------------------------------------------------
# これまでの会話を画面に表示する
# ------------------------------------------------------------
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])


# ------------------------------------------------------------
# 画面下の入力欄
# ------------------------------------------------------------
user_input = st.chat_input("メッセージを入力してください")

if user_input:
    # --- ユーザーのメッセージを表示し、履歴に追加する ---
    with st.chat_message("user"):
        st.markdown(user_input)
    st.session_state.messages.append({"role": "user", "content": user_input})
    
    # --- データベースに保存
    save_message("user", user_input)    # 追加

    # --- LLMに渡すメッセージを作る（システムプロンプト ＋ 直近10件の会話） ---
    messages_for_llm = [{"role": "system", "content": SYSTEM_PROMPT}] + st.session_state.messages[-10:]

    # --- Ollama経由でLLMに送り、回答を表示する ---
    with st.chat_message("assistant"):
        with st.spinner("回答を考えています…"):
            response = ollama.chat(model=MODEL_NAME, messages=messages_for_llm)
        answer = response["message"]["content"]
        st.markdown(answer)

    # 回答も履歴に追加する
    st.session_state.messages.append({"role": "assistant", "content": answer})
    save_message("assistant", answer)   # 追加：データベースに保存

# ------------------------------------------------------------
# 画面サイドに会話履歴の消去を入れる
#   画面の会話だけを消す（データベースには残る）
# ------------------------------------------------------------
with st.sidebar:
    st.header("設定")

    # ボタン設定：会話の履歴を消す
    if st.button("会話を消す"):
        st.session_state.messages = []
