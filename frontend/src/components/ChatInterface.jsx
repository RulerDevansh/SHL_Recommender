import React, { useState, useRef, useEffect } from 'react';
import { Send, Bot, User, Loader2, RefreshCcw } from 'lucide-react';
import RecommendationCard from './RecommendationCard';
import ComparisonUI from './ComparisonUI';
import axios from 'axios';
import { clsx } from 'clsx';
import { twMerge } from 'tailwind-merge';

function cn(...inputs) {
  return twMerge(clsx(inputs));
}

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

export default function ChatInterface() {
  const [messages, setMessages] = useState([
    { role: 'assistant', content: 'Hello! I am your SHL Assessment Expert. How can I help you today? I can recommend assessments based on your job roles or help you compare different tests.' }
  ]);
  const [input, setInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [currentRecommendations, setCurrentRecommendations] = useState([]);
  const [showComparison, setShowComparison] = useState(false);
  
  const messagesEndRef = useRef(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, isLoading]);

  const handleSend = async (e) => {
    e.preventDefault();
    if (!input.trim() || isLoading) return;

    const userMessage = { role: 'user', content: input };
    setMessages(prev => [...prev, userMessage]);
    setInput('');
    setIsLoading(true);
    setCurrentRecommendations([]); // Clear old results while searching

    try {
      const response = await axios.post(`${API_BASE_URL}/chat`, {
        messages: [...messages, userMessage]
      });

      const data = response.data;
      setMessages(prev => [...prev, { role: 'assistant', content: data.reply }]);
      
      if (data.recommendations && data.recommendations.length > 0) {
        setCurrentRecommendations(data.recommendations);
      }
      
      if (data.end_of_conversation) {
        // Handle end of conversation if needed
      }
    } catch (error) {
      console.error('Chat error:', error);
      setMessages(prev => [...prev, { 
        role: 'assistant', 
        content: 'I apologize, but I encountered an error. Please make sure the backend is running and the API key is configured.' 
      }]);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="flex flex-col h-screen bg-slate-950 font-sans text-slate-100">
      {/* Header */}
      <header className="shl-gradient text-white p-4 shadow-xl flex justify-between items-center border-b border-white/10">
        <div className="flex items-center gap-2">
          <Bot size={28} className="text-white shadow-sm" />
          <h1 className="text-xl font-bold tracking-tight">SHL Assessment Advisor</h1>
        </div>
        <button 
          onClick={() => {
            setMessages([{ role: 'assistant', content: 'Hello! I am your SHL Assessment Expert. How can I help you today?' }]);
            setCurrentRecommendations([]);
            setShowComparison(false);
          }}
          className="p-2 hover:bg-white/20 rounded-full transition-colors"
          title="Reset Chat"
        >
          <RefreshCcw size={20} />
        </button>
      </header>

      {/* Main Content */}
      <main className="flex-1 overflow-hidden flex flex-col md:flex-row max-w-7xl mx-auto w-full">
        {/* Chat Area */}
        <div className={cn(
          "flex-1 flex flex-col h-full transition-all duration-300",
          currentRecommendations.length > 0 ? "md:w-1/2" : "w-full"
        )}>
          <div className="flex-1 overflow-y-auto p-4 space-y-4 scroll-smooth">
            {messages.map((m, i) => (
              <div key={i} className={cn(
                "flex w-full animate-slide-up",
                m.role === 'user' ? "justify-end" : "justify-start"
              )}>
                <div className={cn(
                  "max-w-[85%] p-4 rounded-2xl shadow-lg transition-all hover:shadow-xl",
                  m.role === 'user' 
                    ? "bg-shl-blue text-white rounded-tr-none" 
                    : "bg-slate-800 text-slate-100 rounded-tl-none border border-slate-700"
                )}>
                  <div className="flex items-center gap-2 mb-1">
                    {m.role === 'user' ? <User size={14} className="opacity-80" /> : <Bot size={14} className="text-shl-lightBlue" />}
                    <span className="text-[10px] font-bold uppercase tracking-widest opacity-60">
                      {m.role === 'user' ? 'CLIENT' : 'SHL EXPERT'}
                    </span>
                  </div>
                  <p className="whitespace-pre-wrap leading-relaxed text-sm md:text-base">{m.content}</p>
                </div>
              </div>
            ))}
            {isLoading && (
              <div className="flex justify-start animate-fade-in">
                <div className="bg-slate-800 p-4 rounded-2xl rounded-tl-none border border-slate-700 shadow-md flex items-center gap-3">
                  <div className="flex gap-1">
                    <span className="w-2 h-2 bg-shl-lightBlue rounded-full animate-bounce"></span>
                    <span className="w-2 h-2 bg-shl-lightBlue rounded-full animate-bounce [animation-delay:0.2s]"></span>
                    <span className="w-2 h-2 bg-shl-lightBlue rounded-full animate-bounce [animation-delay:0.4s]"></span>
                  </div>
                  <span className="text-slate-400 text-sm font-medium tracking-wide">Analysing Catalog...</span>
                </div>
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>

          {/* Input Area */}
          <div className="p-4 bg-slate-900 border-t border-slate-800">
            <form onSubmit={handleSend} className="flex gap-2">
              <input
                type="text"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                placeholder="Ask about assessments or describe a role..."
                className="flex-1 p-4 bg-slate-800 border border-slate-700 text-white rounded-xl focus:outline-none focus:ring-2 focus:ring-shl-lightBlue/30 transition-all placeholder:text-slate-500"
                disabled={isLoading}
              />
              <button
                type="submit"
                disabled={isLoading || !input.trim()}
                className="bg-shl-blue hover:bg-shl-lightBlue text-white p-4 rounded-xl shadow-lg disabled:opacity-50 disabled:cursor-not-allowed transition-all active:scale-95 group"
              >
                <Send size={24} className="group-hover:translate-x-1 group-hover:-translate-y-1 transition-transform" />
              </button>
            </form>
          </div>
        </div>

        {/* Recommendations Area */}
        {currentRecommendations.length > 0 && (
          <div className="md:w-1/2 h-full bg-slate-900 border-l border-slate-800 overflow-y-auto p-6 animate-fade-in custom-scrollbar">
            <div className="flex justify-between items-center mb-6">
              <h2 className="text-2xl font-bold text-slate-100 tracking-tight">Top Recommendations</h2>
              <button 
                onClick={() => setShowComparison(!showComparison)}
                className="px-4 py-2 bg-slate-800 border border-slate-700 rounded-lg text-shl-lightBlue font-semibold hover:bg-shl-blue hover:text-white transition-all shadow-lg active:scale-95"
              >
                {showComparison ? 'Back to Cards' : 'Compare Assessments'}
              </button>
            </div>
            
            {showComparison ? (
              <ComparisonUI items={currentRecommendations} />
            ) : (
              <div className="grid grid-cols-1 gap-5">
                {currentRecommendations.map((rec, i) => (
                  <RecommendationCard key={i} recommendation={rec} />
                ))}
              </div>
            )}
          </div>
        )}
      </main>
    </div>
  );
}
