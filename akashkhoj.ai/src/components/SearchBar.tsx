import { ArrowUp, Plus, Sparkles, Microscope, BrainCircuit } from "lucide-react";
import { useState } from "react";
import { cn } from "../lib/utils";
import type { SearchMode } from "../services/ai";

interface SearchBarProps {
  onSearch: (query: string) => void;
  className?: string;
  placeholder?: string;
  initialValue?: string;
  isFloating?: boolean;
  searchMode?: SearchMode;
  onSearchModeChange?: (mode: SearchMode) => void;
}

export function SearchBar({ 
  onSearch, 
  className, 
  placeholder = "Ask anything...", 
  initialValue = "", 
  isFloating = false,
  searchMode = "standard",
  onSearchModeChange
}: SearchBarProps) {
  const [query, setQuery] = useState(initialValue);
  const [isPro, setIsPro] = useState(false);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (query.trim()) {
      onSearch(query);
    }
  };

  return (
    <form onSubmit={handleSubmit} className={cn("relative w-full", className)}>
      <div className={cn(
        "relative flex flex-col w-full rounded-2xl border transition-all duration-200",
        isFloating 
          ? "bg-white shadow-lg border-gray-200" 
          : "bg-white shadow-sm border-gray-200 hover:border-gray-300"
      )}>
        <textarea
          className="w-full bg-transparent outline-none text-base text-gray-900 placeholder-gray-400 resize-none p-4 min-h-[60px] max-h-[200px]"
          placeholder={placeholder}
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
              e.preventDefault();
              handleSubmit(e);
            }
          }}
          rows={1}
          style={{ height: 'auto', minHeight: '60px' }}
        />
        
        <div className="flex items-center justify-between px-3 pb-3">
          <div className="flex items-center gap-2">
            <button type="button" className="flex items-center gap-1.5 px-3 py-1.5 rounded-full bg-gray-50 hover:bg-gray-100 text-xs font-medium text-gray-600 transition-colors border border-transparent hover:border-gray-200">
              <Plus className="w-3.5 h-3.5" />
              <span>Attach</span>
            </button>
            
            {onSearchModeChange && (
              <>
                <button 
                  type="button" 
                  onClick={() => onSearchModeChange(searchMode === "deep_research" ? "standard" : "deep_research")}
                  className={cn(
                    "flex items-center gap-1.5 px-3 py-1.5 rounded-full text-xs font-medium transition-colors border",
                    searchMode === "deep_research"
                      ? "bg-blue-50 text-blue-600 border-blue-100" 
                      : "bg-gray-50 text-gray-600 border-transparent hover:bg-gray-100 hover:border-gray-200"
                  )}
                >
                  <Microscope className="w-3.5 h-3.5" />
                  <span>Deep Research</span>
                </button>

                <button 
                  type="button" 
                  onClick={() => onSearchModeChange(searchMode === "deep_insight" ? "standard" : "deep_insight")}
                  className={cn(
                    "flex items-center gap-1.5 px-3 py-1.5 rounded-full text-xs font-medium transition-colors border",
                    searchMode === "deep_insight"
                      ? "bg-purple-50 text-purple-600 border-purple-100" 
                      : "bg-gray-50 text-gray-600 border-transparent hover:bg-gray-100 hover:border-gray-200"
                  )}
                >
                  <BrainCircuit className="w-3.5 h-3.5" />
                  <span>Deep Insight</span>
                </button>
              </>
            )}
          </div>

          <button
            type="submit"
            disabled={!query.trim()}
            className="p-2 rounded-full bg-teal-600 text-white hover:bg-teal-700 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
          >
            <ArrowUp className="w-4 h-4" />
          </button>
        </div>
      </div>
    </form>
  );
}
