# AWS Insight Advisor

An AI-powered AWS service recommendation platform that helps developers and students find the right AWS services for their projects.

## 🌟 Features

- **Intelligent Chatbot**: Conversational AI assistant powered by Ollama that understands your project requirements
- **Intent-Based Dialog**: Natural conversation flow that adapts to user inputs without repetitive questions
- **Rule-Based Recommendations**: Deterministic AWS service selection based on project type, budget, and scale
- **Real-Time Analysis**: Instant recommendations with feasibility scores and cost estimates
- **Free Tier Optimization**: Identifies AWS services available in free tier
- **Project Maturity Assessment**: Evaluates and provides feedback on project ideas

## 🏗️ Architecture

### Frontend
- **Framework**: React + TypeScript + Vite
- **UI Components**: shadcn/ui with Tailwind CSS
- **State Management**: React hooks
- **Routing**: React Router
- **Error Handling**: React Error Boundaries

### Backend
- **Language**: Python 3.x
- **Intent Detection**: Pattern-based NLU
- **Conversation Engine**: Stateful intent-based controller
- **Rule Engine**: Deterministic service selection (1400+ lines)
- **LLM Integration**: Ollama (llama3 model)

## 📋 Prerequisites

- Node.js 18+ or Bun
- Python 3.8+
- Ollama (for conversational AI)

## 🚀 Quick Start

### 1. Clone the Repository
```bash
git clone https://github.com/syedkarim2004/aws-insight-advisor.git
cd aws-insight-advisor
```

### 2. Install Frontend Dependencies
```bash
npm install
# or
bun install
```

### 3. Install Ollama
```bash
# macOS
brew install ollama

# Linux
curl -fsSL https://ollama.com/install.sh | sh

# Pull the llama3 model
ollama pull llama3
```

### 4. Start Ollama Service
```bash
ollama serve
```

### 5. Start the Chatbot Backend
```bash
cd backend
python3 chatbot_intent_based.py
```

The chatbot will run on **http://localhost:5001**

### 6. Start the Frontend
```bash
npm run dev
# or
bun run dev
```

The app will be available at **http://localhost:8080** (or next available port)

## 💬 Using the Chatbot

1. Navigate to `/chat` or click "Chat with Advisor" in the navigation
2. Start with greetings like "hi" or "hello"
3. Try different inputs:
   - "suggest something" - Get project ideas
   - "what" - Get clarification
   - "I want to build a food delivery app for college" - Describe your project
   - "my budget is free tier only" - Specify constraints

The chatbot will:
- ✅ Understand your intent
- ✅ Never repeat questions
- ✅ Extract multiple pieces of information at once
- ✅ Provide AWS recommendations with scores

## 🛠️ Project Structure

```
aws-insight-advisor/
├── src/
│   ├── components/         # React components
│   │   ├── Chatbot.tsx    # Main chat interface
│   │   ├── ChatbotErrorBoundary.tsx
│   │   ├── AnalyzerSection.tsx
│   │   └── ui/            # shadcn/ui components
│   ├── pages/             # Route pages
│   ├── lib/               # Utilities and API services
│   └── types/             # TypeScript types
├── backend/
│   ├── chatbot_intent_based.py  # Intent-based chatbot engine
│   ├── deterministic_engine.py  # Rule-based AWS selector
│   └── hybrid_engine.py         # Combined engine
├── public/                # Static assets
└── docs/                 # Documentation
```

## 🎯 Key Technologies

- **Frontend**: React, TypeScript, Vite, TailwindCSS, shadcn/ui
- **Backend**: Python, Ollama
- **AI/ML**: Intent detection, NLU, LLM integration
- **Cloud**: AWS service knowledge base

## 🧪 Testing

### Backend Testing
```bash
cd backend

# Test chatbot directly
curl -X POST http://localhost:5001/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "hi"}'
```

### Frontend Testing
```bash
npm run test
# or
bun test
```

## 🐛 Troubleshooting

### Chatbot Not Responding
- Check if Ollama is running: `ollama list`
- Verify chatbot backend is running on port 5001
- Check logs in `/tmp/chatbot.log`

### Port Conflicts
- Frontend will automatically try ports 8080, 8081, 8082, etc.
- Backend runs on port 5001 (can be changed in chatbot files)

### Ollama Model Issues
- Ensure llama3 is installed: `ollama pull llama3`
- Model is configured in `chatbot_intent_based.py`

## 🤝 Contributing

Contributions are welcome! Please:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📝 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 👨‍💻 Author

**Syed Abdul Karim**
- GitHub: [@syedkarim2004](https://github.com/syedkarim2004)

## 🙏 Acknowledgments

- AWS for comprehensive service documentation
- Ollama for local LLM integration
- shadcn/ui for beautiful UI components
- The open-source community

## 📧 Contact

For questions or feedback, please open an issue on GitHub.

---

**Built with ❤️ for AWS enthusiasts and cloud learners**
