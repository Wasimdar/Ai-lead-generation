import { Area, AreaChart, CartesianGrid, XAxis, YAxis, ResponsiveContainer, Tooltip } from "recharts";
import {
    ChartContainer,
    ChartTooltip,
    ChartTooltipContent,
} from "@/components/ui/chart";

const data = [
    { day: "Mon", leads: 22, outreach: 15, qualified: 8 },
    { day: "Tue", leads: 32, outreach: 22, qualified: 12 },
    { day: "Wed", leads: 28, outreach: 20, qualified: 10 },
    { day: "Thu", leads: 35, outreach: 25, qualified: 15 },
    { day: "Fri", leads: 42, outreach: 32, qualified: 20 },
    { day: "Sat", leads: 15, outreach: 10, qualified: 5 },
    { day: "Sun", leads: 12, outreach: 8, qualified: 4 },
];

const chartConfig = {
    leads: {
        label: "Leads",
        color: "#6366F1",
    },
    outreach: {
        label: "Outreach",
        color: "#F59E0B",
    },
    qualified: {
        label: "Qualified",
        color: "#10B981",
    },
};

export function WeeklyActivityChart() {
    return (
        <div className="w-full h-[300px]">
            <ChartContainer config={chartConfig} className="h-full w-full">
                <AreaChart
                    data={data}
                    margin={{
                        left: 12,
                        right: 12,
                        top: 12,
                        bottom: 12,
                    }}
                >
                    <CartesianGrid vertical={false} strokeDasharray="3 3" stroke="#E2E8F0" />
                    <XAxis
                        dataKey="day"
                        tickLine={false}
                        axisLine={false}
                        tickMargin={8}
                        tickFormatter={(value) => value}
                        stroke="#64748B"
                        fontSize={12}
                    />
                    <YAxis
                        tickLine={false}
                        axisLine={false}
                        tickMargin={8}
                        stroke="#64748B"
                        fontSize={12}
                    />
                    <ChartTooltip cursor={false} content={<ChartTooltipContent />} />
                    <defs>
                        <linearGradient id="fillLeads" x1="0" y1="0" x2="0" y2="1">
                            <stop offset="5%" stopColor="#6366F1" stopOpacity={0.1} />
                            <stop offset="95%" stopColor="#6366F1" stopOpacity={0} />
                        </linearGradient>
                        <linearGradient id="fillOutreach" x1="0" y1="0" x2="0" y2="1">
                            <stop offset="5%" stopColor="#F59E0B" stopOpacity={0.1} />
                            <stop offset="95%" stopColor="#F59E0B" stopOpacity={0} />
                        </linearGradient>
                        <linearGradient id="fillQualified" x1="0" y1="0" x2="0" y2="1">
                            <stop offset="5%" stopColor="#10B981" stopOpacity={0.1} />
                            <stop offset="95%" stopColor="#10B981" stopOpacity={0} />
                        </linearGradient>
                    </defs>
                    <Area
                        dataKey="qualified"
                        type="natural"
                        fill="url(#fillQualified)"
                        stroke="#10B981"
                        strokeWidth={2}
                        stackId="a"
                    />
                    <Area
                        dataKey="outreach"
                        type="natural"
                        fill="url(#fillOutreach)"
                        stroke="#F59E0B"
                        strokeWidth={2}
                        stackId="a"
                    />
                    <Area
                        dataKey="leads"
                        type="natural"
                        fill="url(#fillLeads)"
                        stroke="#6366F1"
                        strokeWidth={2}
                        stackId="a"
                    />
                </AreaChart>
            </ChartContainer>
        </div>
    );
}
