"use client"

import { Card, CardContent, CardHeader } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { TrendingUp, TrendingDown, ArrowUpRight, ArrowDownRight } from "lucide-react"
import {
  Area,
  AreaChart,
  ResponsiveContainer,
  XAxis,
  YAxis,
  Tooltip,
} from "recharts"

interface StockData {
  symbol: string
  name: string
  price: number
  change: number
  changePercent: number
  high: number
  low: number
  open: number
  volume: string
  marketCap: string
  chartData: { time: string; price: number }[]
}

const sampleStocks: StockData[] = [
  {
    symbol: "TSLA",
    name: "Tesla Inc",
    price: 282.08,
    change: 8.48,
    changePercent: 6.11,
    high: 285.50,
    low: 271.20,
    open: 273.60,
    volume: "142.3M",
    marketCap: "897.2B",
    chartData: [
      { time: "9:30", price: 273 },
      { time: "10:00", price: 275 },
      { time: "10:30", price: 271 },
      { time: "11:00", price: 274 },
      { time: "11:30", price: 278 },
      { time: "12:00", price: 276 },
      { time: "12:30", price: 279 },
      { time: "13:00", price: 282 },
      { time: "13:30", price: 280 },
      { time: "14:00", price: 283 },
      { time: "14:30", price: 281 },
      { time: "15:00", price: 284 },
      { time: "15:30", price: 282 },
    ],
  },
  {
    symbol: "AAPL",
    name: "Apple Inc",
    price: 178.42,
    change: -2.18,
    changePercent: -1.21,
    high: 181.50,
    low: 177.80,
    open: 180.60,
    volume: "58.7M",
    marketCap: "2.81T",
    chartData: [
      { time: "9:30", price: 181 },
      { time: "10:00", price: 180 },
      { time: "10:30", price: 181 },
      { time: "11:00", price: 179 },
      { time: "11:30", price: 180 },
      { time: "12:00", price: 178 },
      { time: "12:30", price: 179 },
      { time: "13:00", price: 177 },
      { time: "13:30", price: 178 },
      { time: "14:00", price: 179 },
      { time: "14:30", price: 178 },
      { time: "15:00", price: 178 },
      { time: "15:30", price: 178 },
    ],
  },
  {
    symbol: "NVDA",
    name: "NVIDIA Corp",
    price: 875.38,
    change: 23.45,
    changePercent: 2.75,
    high: 882.00,
    low: 851.20,
    open: 852.00,
    volume: "45.2M",
    marketCap: "2.16T",
    chartData: [
      { time: "9:30", price: 852 },
      { time: "10:00", price: 858 },
      { time: "10:30", price: 855 },
      { time: "11:00", price: 862 },
      { time: "11:30", price: 868 },
      { time: "12:00", price: 865 },
      { time: "12:30", price: 870 },
      { time: "13:00", price: 872 },
      { time: "13:30", price: 869 },
      { time: "14:00", price: 875 },
      { time: "14:30", price: 878 },
      { time: "15:00", price: 874 },
      { time: "15:30", price: 875 },
    ],
  },
]

function StockPriceCard({ stock }: { stock: StockData }) {
  const isPositive = stock.change >= 0

  return (
    <Card className="overflow-hidden border-border/50 bg-card/80 backdrop-blur-sm">
      <CardHeader className="pb-2">
        <div className="flex items-start justify-between">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-secondary font-semibold text-foreground">
              {stock.symbol.slice(0, 2)}
            </div>
            <div>
              <h3 className="font-semibold text-foreground">{stock.symbol}</h3>
              <p className="text-sm text-muted-foreground">{stock.name}</p>
            </div>
          </div>
          <Badge
            variant="secondary"
            className={`${
              isPositive
                ? "bg-primary/15 text-primary"
                : "bg-destructive/15 text-destructive"
            }`}
          >
            {isPositive ? (
              <TrendingUp className="mr-1 h-3 w-3" />
            ) : (
              <TrendingDown className="mr-1 h-3 w-3" />
            )}
            {isPositive ? "+" : ""}
            {stock.changePercent.toFixed(2)}%
          </Badge>
        </div>
      </CardHeader>

      <CardContent className="space-y-4">
        <div className="flex items-baseline gap-2">
          <span className="text-3xl font-bold text-foreground">
            ${stock.price.toLocaleString("en-US", { minimumFractionDigits: 2 })}
          </span>
          <span
            className={`flex items-center text-sm font-medium ${
              isPositive ? "text-primary" : "text-destructive"
            }`}
          >
            {isPositive ? (
              <ArrowUpRight className="h-4 w-4" />
            ) : (
              <ArrowDownRight className="h-4 w-4" />
            )}
            {isPositive ? "+" : ""}
            {stock.change.toFixed(2)}
          </span>
        </div>



        <div className="h-32 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={stock.chartData}>
              <defs>
                <linearGradient id={`gradient-${stock.symbol}`} x1="0" y1="0" x2="0" y2="1">
                  <stop
                    offset="0%"
                    stopColor={isPositive ? "oklch(0.75 0.18 145)" : "oklch(0.65 0.2 25)"}
                    stopOpacity={0.3}
                  />
                  <stop
                    offset="100%"
                    stopColor={isPositive ? "oklch(0.75 0.18 145)" : "oklch(0.65 0.2 25)"}
                    stopOpacity={0}
                  />
                </linearGradient>
              </defs>
              <XAxis
                dataKey="time"
                axisLine={false}
                tickLine={false}
                tick={{ fontSize: 10, fill: "oklch(0.65 0 0)" }}
                interval="preserveStartEnd"
              />
              <YAxis
                domain={["dataMin - 2", "dataMax + 2"]}
                axisLine={false}
                tickLine={false}
                tick={{ fontSize: 10, fill: "oklch(0.65 0 0)" }}
                width={40}
              />
              <Tooltip
                contentStyle={{
                  backgroundColor: "oklch(0.18 0.005 285)",
                  border: "1px solid oklch(0.28 0.005 285)",
                  borderRadius: "8px",
                  fontSize: "12px",
                  color: "oklch(0.98 0 0)",
                }}
                labelStyle={{ color: "oklch(0.65 0 0)" }}
              />
              <Area
                type="monotone"
                dataKey="price"
                stroke={isPositive ? "oklch(0.75 0.18 145)" : "oklch(0.65 0.2 25)"}
                strokeWidth={2}
                fill={`url(#gradient-${stock.symbol})`}
              />
            </AreaChart>
          </ResponsiveContainer>
        </div>

        <div className="grid grid-cols-2 gap-4 border-t border-border/50 pt-4">
          <div className="space-y-3">
            <div className="flex justify-between text-sm">
              <span className="text-muted-foreground">Open</span>
              <span className="font-medium text-foreground">${stock.open.toFixed(2)}</span>
            </div>
            <div className="flex justify-between text-sm">
              <span className="text-muted-foreground">High</span>
              <span className="font-medium text-foreground">${stock.high.toFixed(2)}</span>
            </div>
            <div className="flex justify-between text-sm">
              <span className="text-muted-foreground">Low</span>
              <span className="font-medium text-foreground">${stock.low.toFixed(2)}</span>
            </div>
          </div>
          <div className="space-y-3">
            <div className="flex justify-between text-sm">
              <span className="text-muted-foreground">Volume</span>
              <span className="font-medium text-foreground">{stock.volume}</span>
            </div>
            <div className="flex justify-between text-sm">
              <span className="text-muted-foreground">Mkt Cap</span>
              <span className="font-medium text-foreground">{stock.marketCap}</span>
            </div>
          </div>
        </div>


      </CardContent>
    </Card>
  )
}

export function StockPriceUI() {
  return (
    <div className="min-h-screen bg-background p-6 md:p-8">
      <div className="mx-auto max-w-6xl">
        <header className="mb-8">
          <h1 className="text-2xl font-bold text-foreground md:text-3xl">Market Overview</h1>
          <p className="mt-1 text-muted-foreground">Real-time stock prices and performance</p>
        </header>

        <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">
          {sampleStocks.map((stock) => (
            <StockPriceCard key={stock.symbol} stock={stock} />
          ))}
        </div>
      </div>
    </div>
  )
}
