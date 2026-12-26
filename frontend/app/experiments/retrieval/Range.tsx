type RangeProps = { label: string; min: number; max: number; value: number; change: (n: number) => void };

export function Range({ label, min, max, value, change }: RangeProps) {
  return (
    <label className="lab-field">
      <span>{label} <strong className="retrieval-value">{value}</strong></span>
      <input type="range" aria-label={label} min={min} max={max} value={value}
        disabled={min === max} onChange={event => change(event.target.valueAsNumber)} />
    </label>
  );
}
