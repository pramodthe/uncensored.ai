"use client";

import { useEffect, useRef } from "react";

export type TradingViewWidgetType = 
  | "mini-symbol-overview" 
  | "advanced-chart" 
  | "profile" 
  | "fundamental-data"
  | "technical-analysis"
  | "heatmap"
  | "screener"
  | "timeline"
  | "ticker-tape";

interface TradingViewWidgetProps {
  symbol: string;
  type?: TradingViewWidgetType;
  height?: number | string;
}

export function TradingViewWidget({ symbol, type = "mini-symbol-overview", height }: TradingViewWidgetProps) {
  const containerRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    const host = containerRef.current;
    if (!host) {
      return;
    }

    // Don't re-render if it's the same symbol and type
    if (host.dataset.symbol === symbol && host.dataset.type === type && host.childElementCount > 0) {
      return;
    }

    host.innerHTML = "";
    host.dataset.symbol = symbol;
    host.dataset.type = type;

    const widget = document.createElement("div");
    widget.id = `tv-widget-${Math.random().toString(36).substring(7)}`;
    widget.className = "tradingview-widget-container__widget h-full w-full";

    const script = document.createElement("script");
    script.type = "text/javascript";
    script.async = true;

    const config: Record<string, any> = {
      symbol,
      width: "100%",
      height: height || (type === "advanced-chart" ? 500 : 250),
      locale: "en",
      colorTheme: "light",
      isTransparent: true,
      autosize: true,
    };

    switch (type) {
      case "mini-symbol-overview":
        script.src = "https://s3.tradingview.com/external-embedding/embed-widget-mini-symbol-overview.js";
        Object.assign(config, {
          dateRange: "1D",
          largeChartUrl: `https://www.tradingview.com/symbols/${symbol.replace(":", "-")}/`,
          chartOnly: false,
          noTimeScale: false,
        });
        break;
      case "advanced-chart":
        // For advanced chart, we use the constructor if it's in a script, or the embed script.
        // The embed script is easier for a quick component.
        script.src = "https://s3.tradingview.com/external-embedding/embed-widget-advanced-chart.js";
        Object.assign(config, {
          interval: "D",
          timezone: "Etc/UTC",
          style: "1",
          allow_symbol_change: true,
          calendar: false,
          support_host: "https://www.tradingview.com",
        });
        break;
      case "profile":
        script.src = "https://s3.tradingview.com/external-embedding/embed-widget-symbol-profile.js";
        break;
      case "fundamental-data":
        script.src = "https://s3.tradingview.com/external-embedding/embed-widget-financials.js";
        Object.assign(config, {
          displayMode: "regular",
        });
        break;
      case "technical-analysis":
        script.src = "https://s3.tradingview.com/external-embedding/embed-widget-technical-analysis.js";
        Object.assign(config, {
          interval: "1D",
        });
        break;
      case "heatmap":
        script.src = "https://s3.tradingview.com/external-embedding/embed-widget-stock-heatmap.js";
        Object.assign(config, {
          hasSymbolTooltip: true,
          isTransparent: true,
          showSymbolLogo: true,
          scale: "total_market_cap",
          market: "america",
        });
        break;
      case "screener":
        script.src = "https://s3.tradingview.com/external-embedding/embed-widget-screener.js";
        Object.assign(config, {
          defaultColumn: "overview",
          defaultScreen: "most_capitalized",
          showToolbar: true,
          market: symbol || "america",
        });
        break;
      case "timeline":
        script.src = "https://s3.tradingview.com/external-embedding/embed-widget-timeline.js";
        Object.assign(config, {
          feedMode: "symbol",
          symbol: symbol,
          displayMode: "regular",
        });
        break;
      case "ticker-tape":
        script.src = "https://s3.tradingview.com/external-embedding/embed-widget-ticker-tape.js";
        Object.assign(config, {
          symbols: [
            { proName: "FOREXCOM:SPX500", title: "S&P 500" },
            { proName: "FOREXCOM:NSXUSD", title: "US 100" },
            { proName: "FX_IDC:EURUSD", title: "EUR/USD" },
            { proName: "BITSTAMP:BTCUSD", title: "Bitcoin" },
            { proName: "BITSTAMP:ETHUSD", title: "Ethereum" },
            { description: "Apple", proName: "NASDAQ:AAPL" },
            { description: "Tesla", proName: "NASDAQ:TSLA" },
            { description: "Nvidia", proName: "NASDAQ:NVDA" },
          ],
          showSymbolLogo: true,
          isTransparent: true,
          displayMode: "adaptive",
        });
        break;
    }

    script.innerHTML = JSON.stringify(config);

    host.appendChild(widget);
    host.appendChild(script);
  }, [symbol, type, height]);

  return (
    <div
      ref={containerRef}
      className="tradingview-widget-container w-full overflow-hidden rounded-2xl bg-background/60"
      style={{ height: height || (type === "advanced-chart" ? 500 : 250) }}
    />
  );
}
