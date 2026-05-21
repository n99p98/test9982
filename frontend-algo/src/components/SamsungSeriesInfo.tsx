export default function SamsungSeriesInfo() {
  return (
    <div className="mt-2 rounded-lg border border-amber-300/80 bg-amber-50/70 dark:bg-amber-900/20 dark:border-amber-800 px-3 py-2 text-xs text-amber-900 dark:text-amber-200">
      <p className="font-semibold">
        Samsung series: S2M, S5M, S5K, S3C, S3F, S3P
      </p>
      <p className="mt-1 opacity-90">
        S3C/S3F/S3P substitutions are rule-gated: package code must match, S3F
        memory upgrades are allowed, S3C speed upgrades require same
        core/revision, and S3P to S3F is preferred for serviceability.
      </p>
      <p className="mt-1 opacity-80">
        For all Samsung ICs, verify firmware, silicon revision, and board-level
        compatibility before production use.
      </p>
    </div>
  );
}
