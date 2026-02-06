import { Link } from "react-router-dom";
import { ArrowLeft } from "lucide-react";
import { Button } from "@/components/ui/button";
import Chatbot from "@/components/Chatbot";
import ChatbotErrorBoundary from "@/components/ChatbotErrorBoundary";

export default function ChatPage() {
  return (
    <div className="min-h-screen bg-background">
      {/* Simple Header */}
      <header className="border-b border-border/50 bg-background/80 backdrop-blur-xl">
        <div className="container mx-auto flex h-14 items-center px-4">
          <Button variant="ghost" size="sm" asChild>
            <Link to="/" className="flex items-center gap-2">
              <ArrowLeft className="h-4 w-4" />
              Back to Home
            </Link>
          </Button>
        </div>
      </header>
      
      {/* Chat Container with Error Boundary */}
      <main className="container mx-auto px-4 py-4">
        <ChatbotErrorBoundary>
          <Chatbot />
        </ChatbotErrorBoundary>
      </main>
    </div>
  );
}
