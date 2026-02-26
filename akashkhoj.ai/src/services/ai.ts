/**
 * AI service — calls the Deep Investigation backend at /api (proxied to port 8123).
 */

const API_BASE = "/api";

export interface SearchResult {
  title: string;
  url: string;
  content: string;
}

export interface GroundingChunk {
  web?: {
    uri?: string;
    title?: string;
  };
}

export interface AIResponse {
  text: string;
  groundingChunks: GroundingChunk[];
}

export type SearchMode = "standard" | "deep_research" | "deep_insight";

/**
 * Extract URLs from markdown-style links and bare https:// URLs in text.
 */
function extractCitations(text: string): GroundingChunk[] {
  const seen = new Set<string>();
  const chunks: GroundingChunk[] = [];

  // Markdown links: [title](url)
  const mdRe = /\[([^\]]*)\]\((https?:\/\/[^\s)]+)\)/g;
  let m: RegExpExecArray | null;
  while ((m = mdRe.exec(text)) !== null) {
    const url = m[2];
    if (!seen.has(url)) {
      seen.add(url);
      chunks.push({ web: { uri: url, title: m[1] || domainOf(url) } });
    }
  }

  // Bare URLs
  const bareRe = /(?<!\()(https?:\/\/[^\s)\]]+)/g;
  while ((m = bareRe.exec(text)) !== null) {
    const url = m[1];
    if (!seen.has(url)) {
      seen.add(url);
      chunks.push({ web: { uri: url, title: domainOf(url) } });
    }
  }
  return chunks;
}

function domainOf(url: string): string {
  try {
    return new URL(url).hostname.replace("www.", "");
  } catch {
    return "source";
  }
}

export async function searchAndAnswer(query: string, mode: SearchMode = "standard"): Promise<AIResponse> {
  try {
    let text = "";
    let groundingChunks: GroundingChunk[] = [];

    if (mode === "standard") {
      const res = await fetch(`${API_BASE}/search`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ query }),
      });
      if (!res.ok) throw new Error(`Search failed: ${res.status}`);
      const data = await res.json();
      text = data.results_text || "No search results returned.";
      groundingChunks = extractCitations(text);

    } else if (mode === "deep_research") {
      const res = await fetch(`${API_BASE}/research`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ case_id: "case_demo", topic: query, depth: 3 }),
      });
      if (!res.ok) throw new Error(`Research failed: ${res.status}`);
      const data = await res.json();
      text = data.report || "No research report returned.";
      groundingChunks = extractCitations(text);

    } else if (mode === "deep_insight") {
      const res = await fetch(`${API_BASE}/insight`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ case_id: "case_demo", topic: query, question: query, depth: 3 }),
      });
      if (!res.ok) throw new Error(`Insight failed: ${res.status}`);
      const data = await res.json();
      text = data.insight_report || "No insight report returned.";
      groundingChunks = extractCitations(text);
    }

    return { text, groundingChunks };
  } catch (error) {
    console.error("Error in searchAndAnswer:", error);
    throw error;
  }
}

export async function generateFollowUpQuestions(context: string): Promise<string[]> {
  try {
    // Use the backend search endpoint with a follow-up prompt to generate questions.
    // This avoids needing a direct Gemini key on the frontend.
    const res = await fetch(`${API_BASE}/search`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        query: `Based on this context, suggest 3 short follow-up questions a user might ask next:\n\n${context.substring(0, 800)}`,
      }),
    });
    if (!res.ok) return [];
    const data = await res.json();
    const text: string = data.results_text || "";
    return text
      .split("\n")
      .filter((line: string) => line.trim().length > 0)
      .map((q: string) => q.replace(/^\d+\.\s*/, "").replace(/^- /, "").trim())
      .slice(0, 3);
  } catch (error) {
    console.error("Error generating follow-up questions:", error);
    return [];
  }
}

/**
 * Fetch the Neo4j knowledge graph for Deep Insight mode.
 */
export async function fetchKnowledgeGraph(caseId: string, limit = 350) {
  const res = await fetch(`${API_BASE}/insight/${encodeURIComponent(caseId)}/graph?limit=${limit}`);
  if (!res.ok) throw new Error(`Graph fetch failed: ${res.status}`);
  return res.json();
}
