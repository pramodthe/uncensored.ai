import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { ExternalLink, Lightbulb, Layers, ArrowRight, Sparkles } from "lucide-react";
import { cn } from "../lib/utils";
import { KnowledgeGraph } from "./KnowledgeGraph";
import type { SearchMode } from "../services/ai";

interface Source {
  title: string;
  url: string;
  snippet?: string;
}

interface AnswerProps {
  answer: string;
  sources: Source[];
  followUpQuestions: string[];
  onFollowUpClick: (question: string) => void;
  isLoading?: boolean;
  searchMode?: SearchMode;
  query?: string;
}

export function Answer({ answer, sources, followUpQuestions, onFollowUpClick, isLoading, searchMode, query }: AnswerProps) {
  return (
    <div className="w-full max-w-3xl space-y-8 animate-in fade-in slide-in-from-bottom-4 duration-500">
      
      {/* Pro Research Status (Mock) */}
      {!isLoading && (
        <div className="flex items-center justify-between bg-white rounded-lg p-3 border border-gray-200 shadow-sm">
          <div className="flex items-center gap-2.5 text-sm font-medium text-gray-700">
            <Sparkles className="w-4 h-4 text-teal-600" />
            <span className="font-semibold text-gray-900">Pro Research</span>
          </div>
          <div className="flex items-center gap-2 text-xs font-medium text-gray-500">
            <span>4 steps completed</span>
            <ArrowRight className="w-3 h-3 text-gray-400" />
          </div>
        </div>
      )}

      {/* Sources Section */}
      {(sources.length > 0 || isLoading) && (
        <div className="space-y-3">
          <div className="flex items-center gap-2 text-base font-semibold text-gray-900">
            <Layers className="w-5 h-5" />
            <span>Sources</span>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 gap-3">
            {isLoading ? (
              // Loading Skeletons for Sources
              Array.from({ length: 4 }).map((_, i) => (
                <div 
                  key={i}
                  className="h-28 p-4 rounded-xl bg-gray-100 animate-pulse"
                >
                  <div className="space-y-2">
                    <div className="h-3 bg-gray-200 rounded w-3/4"></div>
                    <div className="h-3 bg-gray-200 rounded w-1/2"></div>
                  </div>
                </div>
              ))
            ) : (
              sources.map((source, index) => (
                <a
                  key={index}
                  href={source.url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="flex flex-col justify-between p-3 rounded-xl bg-gray-100 hover:bg-gray-200 transition-colors duration-200 group h-28"
                >
                  <h3 className="text-xs font-medium text-gray-800 line-clamp-3 leading-relaxed">
                    {source.title}
                  </h3>
                  <div className="flex items-center gap-2 mt-2">
                    <div className="w-4 h-4 rounded-full bg-white flex-shrink-0 overflow-hidden p-0.5">
                        <img 
                            src={`https://www.google.com/s2/favicons?domain=${new URL(source.url).hostname}&sz=32`} 
                            alt="favicon" 
                            className="w-full h-full object-cover"
                            onError={(e) => { (e.target as HTMLImageElement).style.display = 'none' }}
                        />
                    </div>
                    <span className="text-[10px] text-gray-500 truncate font-medium">
                        {(() => {
                            try {
                                return new URL(source.url).hostname.replace('www.', '');
                            } catch {
                                return 'source';
                            }
                        })()}
                    </span>
                  </div>
                </a>
              ))
            )}
          </div>
        </div>
      )}

      {/* Knowledge Graph (Deep Insight Mode) */}
      {!isLoading && searchMode === 'deep_insight' && query && (
        <KnowledgeGraph query={query} />
      )}

      {/* Answer Section */}
      <div className="space-y-3">
        <div className="flex items-center gap-2 text-base font-semibold text-gray-900">
          <Lightbulb className="w-5 h-5" />
          <span>Answer</span>
        </div>
        <div className="prose prose-slate max-w-none prose-p:text-gray-800 prose-p:leading-7 prose-headings:text-gray-900 prose-headings:font-bold prose-li:text-gray-800 prose-strong:text-gray-900">
          {isLoading ? (
            <div className="space-y-4 animate-pulse">
              <div className="h-4 bg-gray-200 rounded w-full"></div>
              <div className="h-4 bg-gray-200 rounded w-11/12"></div>
              <div className="h-4 bg-gray-200 rounded w-full"></div>
              <div className="h-4 bg-gray-200 rounded w-3/4"></div>
            </div>
          ) : (
            <ReactMarkdown remarkPlugins={[remarkGfm]} components={{
              a: ({ node, ...props }) => (
                <a {...props} target="_blank" rel="noopener noreferrer" className="text-teal-600 hover:underline font-medium" />
              ),
              p: ({ node, ...props }) => (
                <p {...props} className="mb-4 text-[15px] leading-7" />
              ),
              ul: ({ node, ...props }) => (
                <ul {...props} className="list-disc pl-5 space-y-2 mb-4" />
              ),
              li: ({ node, ...props }) => (
                <li {...props} className="pl-1 leading-7" />
              )
            }}>
              {answer}
            </ReactMarkdown>
          )}
        </div>
      </div>
    </div>
  );
}
