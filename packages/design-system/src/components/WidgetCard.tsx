import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "../lib/cn.js";

/**
 * Renders a live query widget (weather / stock / calculation) as a Carbon-styled
 * card. The `data` payload is kind-specific and produced by the widget provider.
 */
export const widgetCardVariants = cva("rxp-widget", {
  variants: {
    kind: {
      weather: "rxp-widget--weather",
      stock: "rxp-widget--stock",
      calculation: "rxp-widget--calculation",
    },
  },
  defaultVariants: { kind: "calculation" },
});

export type WidgetKind = "weather" | "stock" | "calculation";

export interface WidgetCardProps extends VariantProps<typeof widgetCardVariants> {
  kind: WidgetKind;
  title: string;
  data: Record<string, unknown>;
  className?: string;
}

interface WeatherDay {
  date: string;
  high: number;
  low: number;
  precip_pct: number;
}

function WeatherBody({ data }: { data: Record<string, unknown> }) {
  const days = (data.days as WeatherDay[] | undefined) ?? [];
  const unit = (data.unit as string) ?? "°C";
  return (
    <ul className="rxp-widget__days">
      {days.map((d) => (
        <li key={d.date} className="rxp-widget__day">
          <span className="rxp-widget__date">{d.date}</span>
          <span className="rxp-widget__temp">
            {d.high}
            {unit} / {d.low}
            {unit}
          </span>
          <span className="rxp-widget__precip">{d.precip_pct}%</span>
        </li>
      ))}
    </ul>
  );
}

function StockBody({ data }: { data: Record<string, unknown> }) {
  const fields: Array<[string, string]> = [
    ["Close", String(data.close ?? "")],
    ["Open", String(data.open ?? "")],
    ["High", String(data.high ?? "")],
    ["Low", String(data.low ?? "")],
  ];
  return (
    <dl className="rxp-widget__quote">
      {fields.map(([label, value]) => (
        <div key={label}>
          <dt>{label}</dt>
          <dd>{value}</dd>
        </div>
      ))}
    </dl>
  );
}

function CalcBody({ data }: { data: Record<string, unknown> }) {
  return (
    <p className="rxp-widget__calc">
      <code>{String(data.expression ?? "")}</code>
      <span aria-hidden="true"> = </span>
      <strong>{String(data.result ?? "")}</strong>
    </p>
  );
}

export function WidgetCard({ kind, title, data, className }: WidgetCardProps) {
  return (
    <section className={cn(widgetCardVariants({ kind }), className)} aria-label={title}>
      <header className="rxp-widget__title">{title}</header>
      {kind === "weather" ? (
        <WeatherBody data={data} />
      ) : kind === "stock" ? (
        <StockBody data={data} />
      ) : (
        <CalcBody data={data} />
      )}
    </section>
  );
}
