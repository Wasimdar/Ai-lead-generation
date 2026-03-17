import { Cell, Pie, PieChart, ResponsiveContainer } from "recharts";
import {
    ChartContainer,
    ChartTooltip,
    ChartTooltipContent,
} from "@/components/ui/chart";

const data = [
    { name: "High", value: 42, color: "#F59E0B" },
    { name: "Medium", value: 68, color: "#3B82F6" },
    { name: "Exploratory", value: 46, color: "#8B5CF6" },
];

const chartConfig = {
    High: { label: "High", color: "#F59E0B" },
    Medium: { label: "Medium", color: "#3B82F6" },
    Exploratory: { label: "Exploratory", color: "#8B5CF6" },
};

export function PriorityDistributionChart() {
    return (
        <div className="w-full h-[200px]">
            <ChartContainer config={chartConfig} className="h-full w-full">
                <PieChart>
                    <ChartTooltip cursor={false} content={<ChartTooltipContent />} />
                    <Pie
                        data={data}
                        dataKey="value"
                        nameKey="name"
                        innerRadius={60}
                        outerRadius={80}
                        paddingAngle={5}
                    >
                        {data.map((entry, index) => (
                            <Cell key={`cell-${index}`} fill={entry.color} />
                        ))}
                    </Pie>
                </PieChart>
            </ChartContainer>
        </div>
    );
}
