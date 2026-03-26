import { useState, useRef } from 'react';
import { Brain, Upload, Send, Loader2, Sparkles, Network, FileText, ChevronRight } from 'lucide-react';
import { cn } from '@/lib/utils';
import { GraphView } from './GraphView';
import { toast } from 'sonner';
import { env } from '@/app/config/env';
import ReactMarkdown from 'react-markdown';

interface Message {
  role: 'user' | 'assistant';
  content: string;
}

interface GraphNode {
  id: string;
  label: string;
  type: string;
}

interface GraphEdge {
  source: string;
  target: string;
  relation: string;
}

interface InsightGraphResponse {
  nodes: GraphNode[];
  edges: GraphEdge[];
}

export function DeepInsightArea() {
  const [file, setFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [graphData, setGraphData] = useState<{ nodes: GraphNode[]; links: GraphEdge[] } | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [inputValue, setInputValue] = useState('');
  const [chatting, setChatting] = useState(false);

  const fileInputRef = useRef<HTMLInputElement>(null);

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const selectedFile = e.target.files?.[0];
    if (!selectedFile) return;

    if (!selectedFile.name.endsWith('.pdf') && !selectedFile.name.endsWith('.txt')) {
      toast.error('Only PDF and TXT files are supported');
      return;
    }

    setFile(selectedFile);
    setUploading(true);
    setSessionId(null);
    setGraphData(null);
    setMessages([]);

    const formData = new FormData();
    formData.append('file', selectedFile);

    try {
      const response = await fetch(`${env.apiBaseUrl}/api/insight/upload`, {
        method: 'POST',
        body: formData,
      });

      if (!response.ok) throw new Error('Upload failed');

      const data = await response.json();
      setSessionId(data.sessionId);
      
      // Fetch graph data
      const graphRes = await fetch(`${env.apiBaseUrl}/api/insight/graph/${data.sessionId}`);
      const graphJson: InsightGraphResponse = await graphRes.json();
      setGraphData({
        nodes: graphJson.nodes,
        links: graphJson.edges.map((edge) => ({
          ...edge,
          source: edge.source,
          target: edge.target,
        })),
      });
      
      setMessages([{ role: 'assistant', content: data.summary || 'Graph constructed successfully! You can now query the Knowledge Graph.' }]);
      toast.success('Insight graph constructed successfully!');
    } catch (error) {
      console.error(error);
      toast.error('Failed to process document');
    } finally {
      setUploading(false);
    }
  };

  const handleSendMessage = async () => {
    if (!inputValue.trim() || !sessionId || chatting) return;

    const userMessage = inputValue.trim();
    setMessages(prev => [...prev, { role: 'user', content: userMessage }]);
    setInputValue('');
    setChatting(true);

    try {
      const response = await fetch(`${env.apiBaseUrl}/api/insight/chat/${sessionId}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ query: userMessage }),
      });

      if (!response.ok) throw new Error('Chat failed');

      const data = await response.json();
      setMessages(prev => [...prev, { role: 'assistant', content: data.response }]);
    } catch (error) {
      console.error(error);
      toast.error('Failed to get answer');
    } finally {
      setChatting(false);
    }
  };

  return (
    <div className="flex flex-col h-full bg-background relative overflow-hidden">
      <div className="h-16 border-b border-border px-6 flex items-center justify-end bg-card/30 backdrop-blur-md z-10">
        <div className="flex items-center gap-4">
          {file && (
            <div className="hidden md:flex items-center gap-2 px-3 py-1.5 rounded-full bg-muted border border-border text-[10px] font-medium text-muted-foreground">
              <FileText className="w-3 h-3 text-primary" />
              <span className="truncate max-w-[150px]">{file.name}</span>
            </div>
          )}
          <button
            onClick={() => fileInputRef.current?.click()}
            disabled={uploading}
            className="flex items-center gap-2 px-4 py-1.5 rounded bg-vencensored-accent text-white text-[12px] font-bold hover:opacity-90 transition-all shadow-sm disabled:opacity-50"
          >
            {uploading ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Upload className="w-3.5 h-3.5" />}
            {file ? 'Change Document' : 'Upload Document'}
          </button>
          <input
            type="file"
            ref={fileInputRef}
            onChange={handleFileUpload}
            className="hidden"
            accept=".pdf,.txt"
          />
        </div>
      </div>

      {/* Main Content */}
      <div className="flex-1 flex overflow-hidden">
        {/* Graph View (Left) */}
        <div className="flex-[3] p-4 relative bg-vencensored-sidebar/30">
          {graphData ? (
            <GraphView data={graphData} />
          ) : (
            <div className="w-full h-full flex flex-col items-center justify-center border-2 border-dashed border-border/50 rounded-2xl bg-card/20 group hover:bg-card/30 transition-colors">
              <div className="w-16 h-16 rounded-2xl bg-muted/50 flex items-center justify-center mb-4 group-hover:scale-110 transition-transform">
                <Network className="w-8 h-8 text-muted-foreground/50" />
              </div>
              <h2 className="text-lg font-bold text-foreground/80 mb-2 tracking-tight">No graph generated</h2>
              <p className="text-sm text-muted-foreground max-w-xs text-center leading-relaxed">
                Upload a document to build an interactive Knowledge Graph and analyze complex relationships.
              </p>
            </div>
          )}
          
          {uploading && (
            <div className="absolute inset-4 rounded-2xl bg-background/60 backdrop-blur-sm z-20 flex flex-col items-center justify-center">
              <div className="w-20 h-20 relative mb-6">
                <div className="absolute inset-0 rounded-full border-4 border-primary/20 animate-pulse" />
                <div className="absolute inset-0 rounded-full border-4 border-t-primary animate-spin" />
                <Brain className="absolute inset-0 m-auto w-8 h-8 text-primary animate-bounce" />
              </div>
              <p className="text-lg font-bold animate-pulse">Processing Document...</p>
              <p className="text-sm text-muted-foreground mt-2">Extracting entities and building Knowledge Graph</p>
            </div>
          )}
        </div>

        {/* Chat Panel (Right) */}
        <div className="flex-[2] border-l border-border bg-card/20 backdrop-blur-lg flex flex-col">
          <div className="p-4 border-b border-border bg-card/40">
            <h3 className="text-xs font-bold uppercase tracking-widest text-muted-foreground flex items-center gap-2">
              <Sparkles className="w-3 h-3 text-primary" />
              Insights & Analysis
            </h3>
          </div>

          <div className="flex-1 overflow-y-auto p-4 space-y-4 scrollbar-thin scrollbar-thumb-border hover:scrollbar-thumb-muted-foreground/30">
            {messages.length === 0 ? (
              <div className="h-full flex flex-col items-center justify-center text-center p-6 space-y-4">
                <div className="w-12 h-12 rounded-full bg-muted flex items-center justify-center">
                  <ChevronRight className="w-6 h-6 text-muted-foreground/30" />
                </div>
                <p className="text-sm text-muted-foreground italic">
                  Upload a document to start a reasoning-based conversation about the content.
                </p>
              </div>
            ) : (
              messages.map((m, i) => (
                <div key={i} className={cn(
                  "flex flex-col gap-2 max-w-[90%]",
                  m.role === 'user' ? "ml-auto" : "mr-auto"
                )}>
                  <div className={cn(
                    "p-4 rounded-2xl text-[16px] leading-relaxed",
                    m.role === 'user' 
                      ? "bg-vencensored-sidebar text-vencensored-text border border-vencensored-border bg-vencensored-user-msg" 
                      : "bg-white border border-vencensored-border font-medium text-vencensored-text shadow-sm"
                  )}>
                    <div className="prose prose-sm prose-invert max-w-none">
                      <ReactMarkdown>{m.content}</ReactMarkdown>
                    </div>
                  </div>
                </div>
              ))
            )}
            {chatting && (
              <div className="flex mr-auto max-w-[90%]">
                <div className="p-4 rounded-2xl rounded-tl-none bg-muted/80 border border-border/50 flex items-center gap-3">
                  <div className="flex gap-1">
                    <div className="w-1.5 h-1.5 rounded-full bg-primary/40 animate-bounce" style={{ animationDelay: '0ms' }} />
                    <div className="w-1.5 h-1.5 rounded-full bg-primary/60 animate-bounce" style={{ animationDelay: '150ms' }} />
                    <div className="w-1.5 h-1.5 rounded-full bg-primary animate-bounce" style={{ animationDelay: '300ms' }} />
                  </div>
                  <span className="text-[10px] uppercase font-bold tracking-widest text-primary animate-pulse">Reasoning over Graph...</span>
                </div>
              </div>
            )}
          </div>

          {/* Chat Input */}
          <div className="p-4 bg-card/40 border-t border-border mt-auto">
            <div className="relative group">
              <textarea
                value={inputValue}
                onChange={(e) => setInputValue(e.target.value)}
                onKeyDown={(e) => e.key === 'Enter' && !e.shiftKey && handleSendMessage()}
                placeholder={sessionId ? "Ask about the Knowledge Graph..." : "Upload document to chat"}
                disabled={!sessionId || chatting}
                className="w-full bg-background/50 border border-border/80 rounded-xl px-4 py-3 text-sm focus:outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary transition-all resize-none min-h-[50px] pr-12 group-hover:border-border-muted-foreground/30 disabled:opacity-50"
              />
              <button
                onClick={handleSendMessage}
                disabled={!inputValue.trim() || !sessionId || chatting}
                className="absolute right-2 bottom-2 p-2 rounded bg-vencensored-accent text-white hover:opacity-90 transition-all shadow-sm disabled:opacity-50"
              >
                {chatting ? <Loader2 className="w-4 h-4 animate-spin" /> : <Send className="w-4 h-4" />}
              </button>
            </div>
            <p className="text-[10px] text-muted-foreground mt-2 text-center opacity-70">
              GraphRAG uses nodes and edges to contextually resolve your query.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
