/**
 * @license
 * SPDX-License-Identifier: Apache-2.0
 */

import { useState } from "react";
import { SearchBar } from "./components/SearchBar";
import { Answer } from "./components/Answer";
import { searchAndAnswer, generateFollowUpQuestions, type GroundingChunk, type SearchMode } from "./services/ai";

interface Source {
  title: string;
  url: string;
  snippet?: string;
}

export default function App() {
  const [query, setQuery] = useState("");
  const [answer, setAnswer] = useState("");
  const [sources, setSources] = useState<Source[]>([]);
  const [followUpQuestions, setFollowUpQuestions] = useState<string[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [hasSearched, setHasSearched] = useState(false);
  const [searchMode, setSearchMode] = useState<SearchMode>("standard");

  const handleSearch = async (searchQuery: string) => {
    if (!searchQuery.trim()) return;

    setQuery(searchQuery);
    setIsLoading(true);
    setHasSearched(true);
    setAnswer("");
    setSources([]);
    setFollowUpQuestions([]);

    try {
      const result = await searchAndAnswer(searchQuery, searchMode);
      // Clean footnote markers (^1^, ^1,2,3^) that Venice returns without URLs
      const cleanedText = result.text.replace(/\^[\d,\s]+\^/g, "");
      setAnswer(cleanedText);
      
      const mappedSources = result.groundingChunks.map((chunk: GroundingChunk) => ({
        title: chunk.web?.title || "Unknown Source",
        url: chunk.web?.uri || "#",
      })).filter(s => s.url !== "#");
      
      setSources(mappedSources);

      // Generate follow-up questions in the background
      generateFollowUpQuestions(result.text).then(questions => {
        setFollowUpQuestions(questions);
      });

    } catch (error) {
      console.error("Search failed:", error);
      setAnswer("Sorry, I encountered an error while searching. Please try again.");
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#F3F3F3] text-gray-900 font-sans selection:bg-teal-100 selection:text-teal-900">
      
      <main className="min-h-screen flex flex-col transition-all duration-300">
        {!hasSearched ? (
          <div className="flex-1 flex flex-col items-center justify-center px-4 max-w-3xl mx-auto w-full space-y-8 animate-in fade-in zoom-in duration-500">
            
            {/* Uncensored AI Logo */}
            <div className="flex flex-col items-center gap-4">
              <div className="w-16 h-16 bg-black rounded-xl flex items-center justify-center shadow-xl shadow-black/10">
                 <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg" className="w-8 h-8 text-white">
                  <path d="M12 22C17.5228 22 22 17.5228 22 12C22 6.47715 17.5228 2 12 2C6.47715 2 2 6.47715 2 12C2 17.5228 6.47715 22 12 22Z" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
                  <path d="M7 12H17" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
                  <path d="M12 7V17" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
                  <path d="M16 16L19 19" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
                  <path d="M8 8L5 5" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
                </svg>
              </div>
              <h1 className="text-3xl md:text-4xl font-bold text-center text-gray-900 tracking-tight uppercase">
                DECENTRALIZED SEARCH ENGINE
              </h1>
            </div>
            
            <div className="w-full relative z-10">
              <SearchBar 
                onSearch={handleSearch} 
                placeholder="Ask anything..." 
                className="shadow-lg"
                searchMode={searchMode}
                onSearchModeChange={setSearchMode}
              />
            </div>
            
            <div className="flex flex-wrap justify-center gap-2 mt-4">
              {["Latest tech news", "Explain quantum computing", "Best hiking trails", "History of internet"].map((suggestion) => (
                <button
                  key={suggestion}
                  onClick={() => handleSearch(suggestion)}
                  className="px-3 py-1.5 bg-white rounded-full text-xs font-medium text-gray-600 hover:bg-gray-50 hover:text-gray-900 transition-all border border-gray-200 hover:border-gray-300 shadow-sm"
                >
                  {suggestion}
                </button>
              ))}
            </div>
          </div>
        ) : (
          <div className="flex-1 flex flex-col px-4 sm:px-12 py-8 max-w-4xl mx-auto w-full relative">
            {/* Query Header */}
            <h1 className="text-3xl font-bold text-gray-900 mb-8 leading-tight tracking-tight">
              {query}
            </h1>

            <Answer 
              answer={answer} 
              sources={sources} 
              followUpQuestions={followUpQuestions} 
              onFollowUpClick={handleSearch}
              isLoading={isLoading}
              searchMode={searchMode}
              query={query}
            />

            {/* Sticky Follow Up Input */}
            <div className="sticky bottom-4 mt-auto pt-8 bg-gradient-to-t from-[#F3F3F3] via-[#F3F3F3] to-transparent pb-2 z-20">
              <div className="relative max-w-3xl mx-auto">
                <SearchBar 
                  onSearch={handleSearch} 
                  placeholder="Ask follow-up..." 
                  isFloating 
                  className="shadow-lg"
                  searchMode={searchMode}
                  onSearchModeChange={setSearchMode}
                />
              </div>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
