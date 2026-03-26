import { useRef, useState } from 'react';
import {
  ChevronDown,
  FileText,
  Loader2,
  MessageSquarePlus,
  Network,
  Send,
  Sparkles,
  Upload,
} from 'lucide-react';
import ReactMarkdown from 'react-markdown';
import { toast } from 'sonner';

import { env } from '@/app/config/env';
import { cn } from '@/lib/utils';

import { GraphView } from './GraphView';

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

interface DeepInsightAreaProps {
  onNewChat: () => void;
}

export function DeepInsightArea({ onNewChat }: DeepInsightAreaProps) {
  const [file, setFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [graphData, setGraphData] = useState<{ nodes: GraphNode[]; links: GraphEdge[] } | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [inputValue, setInputValue] = useState('');
  const [chatting, setChatting] = useState(false);

  const fileInputRef = useRef<HTMLInputElement>(null);

  const handleFileUpload = async (event: React.ChangeEvent<HTMLInputElement>) => {
    const selectedFile = event.target.files?.[0];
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

      setMessages([
        {
          role: 'assistant',
          content: data.summary || 'Graph constructed successfully. You can now query the knowledge map.',
        },
      ]);
      toast.success('Insight graph constructed successfully');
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
    setMessages((prev) => [...prev, { role: 'user', content: userMessage }]);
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
      setMessages((prev) => [...prev, { role: 'assistant', content: data.response }]);
    } catch (error) {
      console.error(error);
      toast.error('Failed to get answer');
    } finally {
      setChatting(false);
    }
  };

  return (
    <section className="editorial-frame flex h-full min-h-0 flex-col">
      <div className="flex flex-wrap items-start justify-between gap-4 border-b border-border/55 px-4 py-4 sm:px-6 lg:px-8">
        <div className="pt-1 text-sm text-muted-foreground">
          <p className="font-serif text-[1.05rem] text-foreground">Deep insight workspace</p>
          <p className="mt-1 hidden text-[0.96rem] sm:block">
            Build a knowledge graph, then reason through the material in the same editorial shell.
          </p>
        </div>

        <div className="flex items-center gap-3">
          {file && (
            <div className="hidden items-center gap-2 rounded-2xl border border-border/65 bg-paper-elevated px-4 py-3 text-[0.95rem] text-foreground lg:flex">
              <FileText className="h-4 w-4 text-muted-foreground" strokeWidth={1.6} />
              <span className="max-w-[15rem] truncate">{file.name}</span>
            </div>
          )}

          <button
            type="button"
            onClick={onNewChat}
            className="inline-flex h-12 items-center gap-2 rounded-2xl border border-border/65 bg-paper-elevated px-4 text-[1.05rem] text-foreground transition-colors hover:bg-card"
          >
            <MessageSquarePlus className="h-4.5 w-4.5" strokeWidth={1.6} />
            <span>New chat</span>
            <ChevronDown className="h-4 w-4 text-muted-foreground" strokeWidth={1.6} />
          </button>
        </div>
      </div>

      <div className="min-h-0 flex-1 overflow-hidden p-4 sm:p-5 lg:p-6">
        <div className="grid h-full min-h-0 gap-4 xl:grid-cols-[1.35fr_0.9fr]">
          <section className="editorial-paper relative min-h-[320px] overflow-hidden p-4 sm:p-5">
            <div className="mb-4 flex items-center justify-between gap-3">
              <div>
                <p className="font-serif text-[1.75rem] text-foreground">Knowledge map</p>
                <p className="text-[0.96rem] leading-7 text-muted-foreground">
                  Upload a document to transform it into a calmer graph canvas.
                </p>
              </div>

              <button
                type="button"
                onClick={() => fileInputRef.current?.click()}
                disabled={uploading}
                className="inline-flex items-center gap-2 rounded-2xl bg-accent/55 px-4 py-3 text-[0.98rem] text-foreground transition-colors hover:bg-accent disabled:opacity-60"
              >
                {uploading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Upload className="h-4 w-4" strokeWidth={1.6} />}
                <span>{file ? 'Change document' : 'Upload document'}</span>
              </button>
              <input
                type="file"
                ref={fileInputRef}
                onChange={handleFileUpload}
                className="hidden"
                accept=".pdf,.txt"
              />
            </div>

            {graphData ? (
              <div className="h-[calc(100%-4.5rem)] overflow-hidden rounded-[1.45rem] border border-border/60 bg-card/70">
                <GraphView data={graphData} />
              </div>
            ) : (
              <div className="flex h-[calc(100%-4.5rem)] flex-col items-center justify-center rounded-[1.45rem] border border-dashed border-border/70 bg-background/35 px-6 text-center">
                <div className="mb-5 flex h-16 w-16 items-center justify-center rounded-[1.6rem] border border-border/65 bg-paper-elevated">
                  <Network className="h-7 w-7 text-muted-foreground" strokeWidth={1.45} />
                </div>
                <h2 className="font-serif text-[2rem] text-foreground">No graph yet</h2>
                <p className="mt-3 max-w-md text-[1rem] leading-8 text-muted-foreground">
                  Add a PDF or TXT document to construct an interactive graph and start a quieter analysis thread.
                </p>
              </div>
            )}

            {uploading && (
              <div className="absolute inset-4 flex flex-col items-center justify-center rounded-[1.5rem] bg-background/82 backdrop-blur-sm">
                <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
                <p className="mt-5 font-serif text-[2rem] text-foreground">Processing document</p>
                <p className="mt-2 text-[1rem] text-muted-foreground">
                  Extracting entities and laying out the map.
                </p>
              </div>
            )}
          </section>

          <section className="editorial-paper flex min-h-0 flex-col overflow-hidden">
            <div className="border-b border-border/55 px-5 py-4">
              <p className="font-serif text-[1.75rem] text-foreground">Insights</p>
              <p className="text-[0.96rem] leading-7 text-muted-foreground">
                Ask grounded follow-up questions against the uploaded document.
              </p>
            </div>

            <div className="min-h-0 flex-1 overflow-y-auto px-4 py-4 sm:px-5">
              {messages.length === 0 ? (
                <div className="flex h-full flex-col items-center justify-center px-6 text-center">
                  <div className="mb-4 flex h-12 w-12 items-center justify-center rounded-2xl border border-border/65 bg-paper-elevated">
                    <Sparkles className="h-4 w-4 text-muted-foreground" strokeWidth={1.5} />
                  </div>
                  <p className="font-serif text-[1.9rem] text-foreground">Start with a document</p>
                  <p className="mt-3 max-w-sm text-[1rem] leading-8 text-muted-foreground">
                    Upload a document to begin a reasoning-based conversation about the content.
                  </p>
                </div>
              ) : (
                <div className="space-y-4">
                  {messages.map((message, index) => (
                    <div
                      key={`${message.role}-${index}`}
                      className={cn(
                        'max-w-[92%] rounded-[1.6rem] border px-4 py-3 text-[1rem] leading-8',
                        message.role === 'user'
                          ? 'ml-auto border-border/60 bg-secondary/90 text-foreground'
                          : 'border-border/60 bg-background/55 text-foreground'
                      )}
                    >
                      <div className="prose prose-sm max-w-none prose-p:my-0 prose-headings:font-serif prose-headings:text-foreground prose-strong:text-foreground prose-li:text-foreground">
                        <ReactMarkdown>{message.content}</ReactMarkdown>
                      </div>
                    </div>
                  ))}

                  {chatting && (
                    <div className="inline-flex items-center gap-3 rounded-2xl border border-border/60 bg-paper-elevated px-4 py-3 text-[0.95rem] text-muted-foreground">
                      <Loader2 className="h-4 w-4 animate-spin" />
                      <span>Reasoning over the knowledge graph...</span>
                    </div>
                  )}
                </div>
              )}
            </div>

            <div className="border-t border-border/55 p-4 sm:p-5">
              <div className="rounded-[1.55rem] border border-border/65 bg-background/45 px-4 py-4">
                <textarea
                  value={inputValue}
                  onChange={(event) => setInputValue(event.target.value)}
                  onKeyDown={(event) => {
                    if (event.key === 'Enter' && !event.shiftKey) {
                      event.preventDefault();
                      void handleSendMessage();
                    }
                  }}
                  placeholder={sessionId ? 'Ask about the knowledge graph privately...' : 'Upload a document to begin'}
                  disabled={!sessionId || chatting}
                  className="min-h-[72px] w-full resize-none border-0 bg-transparent px-0 py-0 text-[1.02rem] leading-8 text-foreground outline-none placeholder:text-muted-foreground disabled:opacity-60"
                />

                <div className="mt-4 flex items-center justify-between gap-4 border-t border-border/55 pt-4">
                  <p className="text-[0.86rem] uppercase tracking-[0.16em] text-muted-foreground">
                    Graph-backed private analysis
                  </p>
                  <button
                    type="button"
                    onClick={() => void handleSendMessage()}
                    disabled={!inputValue.trim() || !sessionId || chatting}
                    className="flex h-10 w-10 items-center justify-center rounded-2xl bg-primary/90 text-foreground transition-colors hover:bg-primary disabled:opacity-55"
                  >
                    {chatting ? <Loader2 className="h-4 w-4 animate-spin" /> : <Send className="h-4 w-4" strokeWidth={1.8} />}
                  </button>
                </div>
              </div>
            </div>
          </section>
        </div>
      </div>
    </section>
  );
}
