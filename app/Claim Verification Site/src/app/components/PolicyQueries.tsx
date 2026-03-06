import { useState, useRef, useEffect } from 'react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from './ui/card';
import { Input } from './ui/input';
import { Button } from './ui/button';
import { Accordion, AccordionContent, AccordionItem, AccordionTrigger } from './ui/accordion';
import { Send, Bot, User, Loader2 } from 'lucide-react';

interface ChatMessage {
  id: string;
  role: 'user' | 'bot' | 'status';
  content: string;
}

const faqs = [
  {
    question: 'What types of damage are covered under the policy?',
    answer: 'Our comprehensive policy covers collision damage, theft, fire, natural disasters, vandalism, and third-party liability. However, wear and tear, mechanical breakdowns, and intentional damage are not covered.'
  },
  {
    question: 'How long does claim processing take?',
    answer: 'Most claims are processed within 5-7 business days after all required documentation is received. Complex claims may take up to 14 business days.'
  },
  {
    question: 'What documents do I need to submit with my claim?',
    answer: 'You need to submit: 1) Photos of the damage, 2) Police report (if applicable), 3) Vehicle registration documents, 4) Valid driver\'s license, 5) Insurance policy number, and 6) A detailed description of the incident.'
  },
  {
    question: 'Can I choose my own repair shop?',
    answer: 'Yes, you can choose from our network of authorized repair centers or use your preferred garage.'
  },
  {
    question: 'What is the deductible amount?',
    answer: 'The deductible varies based on your policy type. Standard policies have a ₹2,000 deductible. Check your policy documents for exact details.'
  },
  {
    question: 'Is rental car coverage included?',
    answer: 'Rental car coverage is available as an add-on to most policies. It covers rental costs up to ₹2,500/day for a maximum of 30 days.'
  }
];

export function PolicyQueries() {
  const [question, setQuestion] = useState('');
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      id: 'welcome',
      role: 'bot',
      content: 'Hello! I\'m the **Policy Assistant**. I can help answer any questions about your insurance coverage. Ask me anything! 📄'
    }
  ]);
  const [isStreaming, setIsStreaming] = useState(false);
  const chatEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const handleAskQuestion = async (q: string) => {
    if (!q.trim() || isStreaming) return;

    const userMsg: ChatMessage = {
      id: Date.now().toString(),
      role: 'user',
      content: q,
    };
    setMessages(prev => [...prev, userMsg]);
    setQuestion('');
    setIsStreaming(true);

    // Add a placeholder status message
    const statusId = `status-${Date.now()}`;
    setMessages(prev => [...prev, { id: statusId, role: 'status', content: 'Analyzing policy documents...' }]);

    try {
      const response = await fetch('/chat/stream', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question: q }),
      });

      if (!response.ok) throw new Error('Server error');

      const reader = response.body!.getReader();
      const decoder = new TextDecoder('utf-8');

      while (true) {
        const { value, done } = await reader.read();
        if (done) break;

        const chunk = decoder.decode(value);
        const lines = chunk.split('\n');

        for (const line of lines) {
          const trimmed = line.replace(/^data:\s*/, '').trim();
          if (!trimmed) continue;

          try {
            const data = JSON.parse(trimmed);

            if (data.type === 'status') {
              // Update status message
              setMessages(prev =>
                prev.map(m => m.id === statusId ? { ...m, content: data.message } : m)
              );
            } else if (data.type === 'answer') {
              // Remove status, add final answer
              setMessages(prev => [
                ...prev.filter(m => m.id !== statusId),
                { id: `answer-${Date.now()}`, role: 'bot', content: data.message }
              ]);
            } else if (data.type === 'error') {
              setMessages(prev => [
                ...prev.filter(m => m.id !== statusId),
                { id: `error-${Date.now()}`, role: 'bot', content: `Error: ${data.message}` }
              ]);
            }
          } catch {
            // Ignore unparseable lines (SSE comments etc)
          }
        }
      }
    } catch {
      setMessages(prev => [
        ...prev.filter(m => m.id !== statusId),
        { id: `error-${Date.now()}`, role: 'bot', content: 'Failed to connect to the assistant server.' }
      ]);
    } finally {
      setIsStreaming(false);
    }
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    handleAskQuestion(question);
  };

  const formatMessage = (text: string) => {
    // Bold
    let formatted = text.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
    // Italic
    formatted = formatted.replace(/\*(.*?)\*/g, '<em>$1</em>');
    // Line breaks
    formatted = formatted.replace(/\n/g, '<br/>');
    return formatted;
  };

  return (
    <div className="space-y-6">
      {/* Chat Interface */}
      <Card className="flex flex-col border-0 shadow-lg" style={{ height: '32rem' }}>
        <CardHeader className="pb-4 bg-gradient-to-r from-blue-50 to-indigo-50 border-b">
          <CardTitle className="flex items-center gap-2 text-blue-900">
            <Bot className="h-6 w-6 text-blue-600" />
            Policy Assistant
          </CardTitle>
          <CardDescription className="text-blue-700/80">
            Ask questions about your coverage — answers are sourced directly from your policy documents
          </CardDescription>
        </CardHeader>
        <CardContent className="flex-1 flex flex-col overflow-hidden p-0">
          {/* Messages Area */}
          <div className="flex-1 overflow-y-auto px-6 py-4 space-y-4">
            {messages.map((msg) => (
              <div
                key={msg.id}
                className={`flex gap-3 ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
              >
                {msg.role !== 'user' && (
                  <div className="flex-shrink-0 mt-1">
                    <Bot className="h-6 w-6 text-blue-600" />
                  </div>
                )}
                <div
                  className={`max-w-[80%] rounded-xl px-4 py-3 text-sm leading-relaxed ${msg.role === 'user'
                    ? 'bg-blue-600 text-white rounded-br-sm'
                    : msg.role === 'status'
                      ? 'bg-amber-50 text-amber-800 border border-amber-200 animate-pulse'
                      : 'bg-gray-100 text-gray-800 rounded-bl-sm'
                    }`}
                >
                  {msg.role === 'status' ? (
                    <div className="flex items-center gap-2">
                      <Loader2 className="h-4 w-4 animate-spin" />
                      <span>{msg.content}</span>
                    </div>
                  ) : (
                    <span dangerouslySetInnerHTML={{ __html: formatMessage(msg.content) }} />
                  )}
                </div>
                {msg.role === 'user' && (
                  <div className="flex-shrink-0 mt-1">
                    <User className="h-6 w-6 text-gray-400" />
                  </div>
                )}
              </div>
            ))}
            <div ref={chatEndRef} />
          </div>

          {/* Input Area */}
          <form onSubmit={handleSubmit} className="border-t px-6 py-4 flex gap-3">
            <Input
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              placeholder="Ask about your policy..."
              disabled={isStreaming}
              className="flex-1"
            />
            <Button type="submit" disabled={isStreaming || !question.trim()} size="icon">
              <Send className="h-4 w-4" />
            </Button>
          </form>
        </CardContent>
      </Card>

      {/* FAQs */}
      <Card>
        <CardHeader>
          <CardTitle>Frequently Asked Questions</CardTitle>
          <CardDescription>
            Click any question to see the answer, or click "Ask AI" to get a detailed response from the policy document
          </CardDescription>
        </CardHeader>
        <CardContent>
          <Accordion type="single" collapsible className="w-full">
            {faqs.map((faq, index) => (
              <AccordionItem key={index} value={`item-${index}`}>
                <AccordionTrigger>{faq.question}</AccordionTrigger>
                <AccordionContent className="text-gray-600">
                  <p className="mb-2">{faq.answer}</p>
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => handleAskQuestion(faq.question)}
                    disabled={isStreaming}
                  >
                    <Bot className="mr-2 h-3 w-3" />
                    Ask AI for more detail
                  </Button>
                </AccordionContent>
              </AccordionItem>
            ))}
          </Accordion>
        </CardContent>
      </Card>
    </div>
  );
}
