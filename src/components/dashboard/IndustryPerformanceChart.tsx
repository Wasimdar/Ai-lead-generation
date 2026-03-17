import { PolarAngleAxis, PolarGrid, Radar, RadarChart } from "recharts";
import {
    ChartContainer,
    ChartTooltip,
    ChartTooltipContent,
} from "@/components/ui/chart";

const data = [
    { industry: "SaaS", quality: 85 },
    { industry: "Healthcare", quality: 65 },
    { industry: "BFSI", quality: 45 },
    { industry: "Retail", quality: 75 },
    { industry: "Manufacturing", quality: 55 },
];

const chartConfig = {
    quality: {
        label: "Lead Quality",
        color: "#F59E0B",
    },
};

export function IndustryPerformanceChart() {
    return (
        <div className="w-full h-[300px] flex items-center justify-center">
            <ChartContainer config={chartConfig} className="h-full w-full max-w-[400px]">
                <RadarChart data={data}>
                    <ChartTooltip cursor={false} content={<ChartTooltipContent />} />
                    <PolarGrid stroke="#E2E8F0" />
                    <PolarAngleAxis dataKey="industry" tick={{ fill: "#64748B", fontSize: 12 }} />
                    <Radar
                        dataKey="quality"
                        fill="#F59E0B"
                        fillOpacity={0.6}
                        stroke="#F59E0B"
                        strokeWidth={2}
                    />
                </RadarChart>
            </ChartContainer>
        </div>
    );
}
