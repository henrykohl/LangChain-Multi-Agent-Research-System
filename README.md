# LangChain Multi-Agent Research System

A powerful multi-agent research system built with LangChain that autonomously researches topics, gathers information, writes comprehensive reports, and evaluates their quality using AI-powered agents.

<p align="center">
  <strong>🔬 Research Automation • 🤖 Multi-Agent Orchestration • 📝 Intelligent Report Generation</strong>
</p>

---

## 🌟 Features

- **Multi-Agent Architecture**: Specialized agents for searching, reading, writing, and critiquing
- **Automated Web Research**: Intelligent web search with Tavily API
- **Smart Content Extraction**: Advanced web scraping with multiple fallback strategies
- **AI-Powered Report Generation**: Automatically generates structured research reports
- **Quality Evaluation**: Built-in critic agent for report validation and scoring
- **Interactive UI**: Streamlit-based user interface for easy interaction
- **Pipeline Orchestration**: Seamless coordination of multiple agents

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────┐
│           Streamlit UI (app.py)                     │
│      Multi-Agent Research Assistant Interface       │
└──────────────────┬──────────────────────────────────┘
                   │
┌──────────────────▼──────────────────────────────────┐
│      Research Pipeline (pipeline.py)                │
│        Orchestrates multi-agent workflow            │
└──────────────────┬──────────────────────────────────┘
                   │
    ┌──────────────┼──────────────┐
    │              │              │
┌───▼───┐    ┌────▼─────┐   ┌───▼────┐
│Search │    │   Reader  │   │ Writer │
│Agent  │    │   Agent   │   │ Chain  │
└───┬───┘    └────┬─────┘   └───┬────┘
    │             │             │
    │  ┌──────────▼─────────┐   │
    └─▶│  Tools Layer       │◀──┘
       │                    │
       │ • web_search      │
       │ • scrape_url      │
       │                    │
       └────────┬───────────┘
                │
            ┌───▼────────┐
            │ Critic     │
            │ Chain      │
            └────────────┘
```

### Agent Responsibilities

- **Search Agent**: Discovers relevant information across the web using Tavily
- **Reader Agent**: Extracts clean, readable content from URLs
- **Writer Chain**: Composes structured, professional research reports
- **Critic Chain**: Evaluates reports and provides improvement suggestions

---

## 🛠️ Technologies Used

| Technology | Purpose |
|-----------|---------|
| **LangChain** | Multi-agent orchestration and chain management |
| **OpenAI GPT-4o-mini** | Language model for agents and chains |
| **Streamlit** | Interactive web UI |
| **Tavily API** | Web search and information retrieval |
| **BeautifulSoup4** | HTML parsing and content extraction |
| **Trafilatura** | Web content extraction |
| **Readability-lxml** | Article content extraction |
| **Python-dotenv** | Environment configuration management |
| **Rich** | Terminal output formatting |

---

## 📋 Prerequisites

- Python 3.11 or higher
- OpenAI API Key
- Tavily API Key

---

## 🚀 Installation

### 1. Clone the Repository

```bash
git clone https://github.com/yourusername/LangChain-Multi-Agent-Research-System.git
cd LangChain-Multi-Agent-Research-System
```

### 2. Create Environment (Conda)

```bash
conda create -n langagent python=3.11 -y
conda activate langagent
```

Or with venv:

```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Create a `.env` file in the project root:

```bash
OPENAI_API_KEY=your_openai_api_key_here
TAVILY_API_KEY=your_tavily_api_key_here
```

Get your keys from:
- [OpenAI API](https://platform.openai.com/api-keys)
- [Tavily API](https://tavily.com)

---

## 💡 Usage

### Run with Streamlit UI (Recommended)

```bash
streamlit run app.py
```

Then open `http://localhost:8501` in your browser.

### Run as a Script

```bash
python main.py
```

Edit the `topic` variable in `main.py` to research different topics.

---

## 📁 Project Structure

```
.
├── app.py                      # Streamlit web interface
├── main.py                     # CLI entry point
├── requirements.txt            # Python dependencies
├── README.md                   # This file
├── LICENSE                     # License file
├── demo.excalidraw            # Architecture diagram
│
└── src/
    ├── __init__.py
    ├── agents/
    │   ├── __init__.py
    │   └── agents.py           # Search, Reader, Writer, Critic agents
    ├── tools/
    │   ├── __init__.py
    │   └── tools.py            # web_search, scrape_url tools
    └── pipelines/
        ├── __init__.py
        └── pipeline.py         # Main research orchestration
```

---

## 🔄 Workflow

1. **User Input**: Enter a research topic via UI or script
2. **Search Phase**: Search agent queries the web using Tavily
3. **Reading Phase**: Reader agent extracts content from relevant URLs
4. **Writing Phase**: Writer chain synthesizes findings into a structured report
5. **Review Phase**: Critic chain evaluates the report and provides scores
6. **Output**: Display final report with feedback and scores

---

## 📊 Example Output

The system generates reports with:
- Comprehensive introduction and background
- Key findings with detailed explanations
- Well-sourced conclusions
- Structured sections and proper formatting
- Quality scores from 1-10

---

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

---

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## 🙏 Acknowledgments

- Built with [LangChain](https://langchain.com/)
- Search powered by [Tavily](https://tavily.com)
- UI built with [Streamlit](https://streamlit.io/)
- Inspired by agentic AI research patterns

---

## 📧 Support

For support, open an issue on GitHub or contact the maintainers.

**Happy Researching! 🚀**

---

# Lecture resource

* [Lecture Video](https://www.youtube.com/watch?v=9bGYJ68qvAA)

* Github Repository：[Search-Weather-AI-Agent-using-LangChain](https://github.com/entbappy/LangChain-Multi-Agent-Research-System)

* Main Project Repository：[Complete-Agentic-AI-Course](https://github.com/henrykohl/Complete-Agentic-AI-Course)

# My Notes

* 上傳 `demo.excalidraw`

* 執行
  ```bash
  conda create -n langagent python=3.11 -y
  conda activate langagent
  ```
  - 覺得用 `-p` 比較明瞭

* 建立 `requirements.txt`

* 執行安裝
  ```bash
  pip install -r requirements.txt
  ```

 * (32:00) 建立資料夾
  - `src`
  - `src/tools`
  - `src/agents`
  - `src/pipelines`

* 完成 `.env` 
  ```python
  OPENAI_API_KEY = ""

  TAVILY_API_KEY = ""
  ```
  - 安全議題 `.env` 並不被保存在 Github Repository
  - 每當當要實際運行此專案時，`.env` 需要每每建立一次 

* 完成部分 `src/tools/tools.py`
  - "web_search" 部分函式
    ```python
    def web_search(query : str) -> str:
        results = tavily.search(query=query,max_results=5)
        print(results)
    ```

* 完成部分 `main.py`
  ```python
  from src.tools.tools import web_search
  
  web_search("Lastest news on AI research") 
  ```

* (44:01) 執行 (共顯示 5 筆結果 -- inside the key of 'results')
  ```bash 
  python main.py
  ```

* (47:45) 完成部分 `src/tools/tools.py`
  - "web_search" 完整函式，但未加裝飾器 `@tool`
    
* 完成部分 `main.py`
  ```python
  from src.tools.tools import web_search
  
  output = web_search("Lastest news on AI research") 
  print(output)
  ```

* 完成 `src/tools/tools.py`
  - "scrape_url" 完整函式，
    - Lecture 示意用 ChatGPT 產生此函式

* 完成部分 `main.py`
  ```python
  from src.tools.tools import web_search, scrape_url

  results = scrape_url("https://www.reddit.com/r/artificial/") 
  print(results)
  ```

* (52:46) 執行
  ```bash
  python main.py
  ```

* (54:30) 完成完整 `src/tools/tools.py`
  - 兩個函式都加上裝飾器 `@tool`

* 修改 `main.py`
  ```python
  from src.tools.tools import web_search, scrape_url

  r = web_search.invoke("What is the latest research on using AI for climate change mitigation?")
  print(r)
  ```

* (55:12) 執行
  ```bash
  python main.py
  ```

* (58:02-1:00:45)
  - 解釋/搜尋 "Is create_agent and create_react_agent same in LangChain?" 
  - "create_agent" 是新版
  - "create_react_agent" 是舊版，需搭配其他函式 that is AgentExecutor
    - AgentExecutor 執行 Thought/Action/Observation 三步驟

* (1:01:00) 完成 `src/agents/agents.py`

* (1:11:15) 完成 `src/pipelines/pipeline.py`

* (1:19:00) 完成最後版 `main.py`

* (1:19:50) 執行 
  ```bash
  python main.py
  ```

* (1:22:05) 完成 `app.py`

* (1:24:00) 執行
  ```bash
  streamlit run app.py
  ```

* (1:32:11) 在 vscode 按下 Toggle Secondary Side Bar
  - 針對 `app.py` 於 "Describe what to build" 輸入
    - “Update the readme file for this project like a open source repo. Mention how to install and technoloed used here, and brif architecture”

* (1:34:32) 開啟瀏覽器登入 [Render](https://render.com)
  - 建立 New Web Service
  - 在 "Public Git Repository" 填入此專案的 git repository 的網址，按下 **Connect**
    - "Build command"：
      - "pip install -r requirements.txt"
    - "Start Command"：
      - `streamlit run app.py --server.port $PORT --server.address 0.0.0.0`
    - "Instance Type"：
      - "Free"
    - "Environment Variables"
      - 新增 OPENAI_API_KEY 與 對應的值
      - 新增 TAVILY_API_KEY 與 對應的值
    - 按下 **Deploy Web Service** (需要花一點時間)
  - 部署成功後，在 Dashboad/Settings 中取得網址並實際測試
    - 服務上線後，在服務頁面頂部或左側資訊區會看到一組 *.onrender.com 的公開網
  - 用瀏覽器開啟那一個公開網址
    - 在 Research Topic 輸入問題 "All Latest AI Agents in 2026"
    - 按下 "Run Research Pipeline"

* (1:40:20) Delete Instance 在 Render.com
  - "Dashboard" -> "setting" -> 按下 "Delete Web Service" (於頁面最下方) 
  - 輸入指定**粗體**文字 -> 按下 "Delete Web Service" 

* 補充：`ArchNotes.md`
  - 對專案架構與程式細節的詳細說明

* 補充：`experiments.ipynb`
  - 自行將此專案運行於 Colab 上的實作