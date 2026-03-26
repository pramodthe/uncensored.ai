"use client";

import { useEffect, useRef, memo } from "react";
import { Card } from "@/components/ui/card";

export function FinancialsCard({ data }: { data: { symbol: string } }) {
  const symbol = data.symbol;
  const container = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!container.current) return;
    const script = document.createElement("script");
    script.src = "https://s3.tradingview.com/external-embedding/embed-widget-financials.js";
    script.type = "text/javascript";
    script.async = true;
    script.innerHTML = `
      {
        "isTransparent": true,
        "largeChartUrl": "",
        "displayMode": "regular",
        "width": "100%",
        "height": "100%",
        "colorTheme": "light",
        "symbol": "${symbol}",
        "locale": "en"
      }`;

    container.current.appendChild(script);

    return () => {
      if (container.current) {
        const scriptElement = container.current.querySelector("script");
        if (scriptElement) {
          container.current.removeChild(scriptElement);
        }
      }
    };
  }, [symbol]);

  return (
    <Card className="w-full overflow-hidden border bg-background shadow-sm hover:shadow-md transition-shadow">
      <div style={{ height: "500px", width: "100%" }}>
        <div className="tradingview-widget-container" ref={container} style={{ height: "100%", width: "100%" }}>
          <div className="tradingview-widget-container__widget" style={{ height: "calc(100% - 32px)", width: "100%" }}></div>
        </div>
      </div>
    </Card>
  );
}

export default memo(FinancialsCard);
