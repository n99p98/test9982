export interface DiffChunk {
  text: string;
  changed: boolean;
}

/**
 * Returns a character-level diff of `substitute` relative to `original`
 * using the Longest Common Subsequence algorithm.
 *
 * Each chunk describes a run of characters in the *substitute* string that
 * are either unchanged (present in original at the same relative position)
 * or changed/added (not part of the LCS).
 */
export function diffMpn(original: string, substitute: string): DiffChunk[] {
  const a = original.toUpperCase();
  const b = substitute.toUpperCase();
  const m = a.length;
  const n = b.length;

  // Build LCS DP table
  const dp: number[][] = Array.from({ length: m + 1 }, () =>
    new Array(n + 1).fill(0),
  );
  for (let i = 1; i <= m; i++) {
    for (let j = 1; j <= n; j++) {
      dp[i][j] =
        a[i - 1] === b[j - 1]
          ? dp[i - 1][j - 1] + 1
          : Math.max(dp[i - 1][j], dp[i][j - 1]);
    }
  }

  // Trace back through the substitute string only
  const chars: Array<{ char: string; changed: boolean }> = [];
  let i = m;
  let j = n;
  while (j > 0) {
    if (i > 0 && a[i - 1] === b[j - 1]) {
      chars.push({ char: b[j - 1], changed: false });
      i--;
      j--;
    } else {
      chars.push({ char: b[j - 1], changed: true });
      j--;
    }
  }
  chars.reverse();

  // Merge consecutive runs with the same `changed` flag into chunks
  const chunks: DiffChunk[] = [];
  for (const { char, changed } of chars) {
    if (chunks.length > 0 && chunks[chunks.length - 1].changed === changed) {
      chunks[chunks.length - 1].text += char;
    } else {
      chunks.push({ text: char, changed });
    }
  }
  return chunks;
}
