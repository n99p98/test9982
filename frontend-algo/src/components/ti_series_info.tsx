/**
 * TI supported series info panel.
 * Shown beneath the brand selector when "TI" is selected.
 *
 * To add / update supported series, edit the GROUPED_SERIES array below.
 */

interface GroupedSeriesEntry {
  label: string;
  prefixes: string;
  description: string;
  examples: string;
}

const GROUPED_SERIES: GroupedSeriesEntry[] = [
  {
    label: "Logic & Translation",
    prefixes: "74xx, TXB/TXS",
    description: "Logic gates/buffers and level translation",
    examples:
      "74xx: TTL/LS/HC/LVC/AHC variants; TXB/TXS: SPI/UART/JTAG + I²C/SMBus translators (1.65 V to 5.5 V, 1/2/4/6/8-bit)",
  },
  {
    label: "Power & Linear",
    prefixes: "LM, TPS5/6/7xx",
    description: "Analog and power management families",
    examples:
      "LM: op-amps/comparators/regulators (LM358, LM324, LM339, LM317...); TPS: buck/boost/LDO (TPS5430, TPS61093, TPS7A4700...)",
  },
  {
    label: "Interface & Drivers",
    prefixes: "TCA, DRV",
    description: "I²C/SMBus interface ICs and driver/sensor families",
    examples:
      "TCA: expanders/mux/switches/buffers (TCA9548APWR, TCA9555PWR...); DRV: motor/gate drivers and Hall sensors (DRV88xx, DRV50xx)",
  },
];
const NS_LEGACY_NOTE = "NS legacy suffixes are handled automatically.";

const NS_LEGACY_CODES = ["/NOPB", "-5.0", "X", "Y"] as const;

export default function TiSeriesInfo() {
  return (
    <div className="mt-2 rounded-lg border border-blue-200 dark:border-blue-800 bg-blue-50 dark:bg-blue-950/40 px-4 py-3 text-xs text-blue-800 dark:text-blue-300">
      <p className="font-semibold mb-1.5">Supported TI series</p>

      <ul className="space-y-1">
        {GROUPED_SERIES.map((s) => (
          <li key={s.label}>
            <span className="font-medium">
              {s.label} ({s.prefixes}) —{" "}
            </span>
            {s.description} · <span className="opacity-75">{s.examples}</span>
          </li>
        ))}
      </ul>

      <p className="mt-2 text-blue-500 dark:text-blue-400">
        {NS_LEGACY_NOTE}{" "}
        {NS_LEGACY_CODES.map((code, i) => (
          <span key={code}>
            <code className="font-mono">{code}</code>
            {i < NS_LEGACY_CODES.length - 1 && ", "}
          </span>
        ))}
      </p>
    </div>
  );
}
