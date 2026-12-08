export const RECALC_START = "2025-11-01T21:00:00+09:00";

export function participationPenalty(count) {
  if (!Number.isInteger(count) || count < 1) {
    throw new RangeError("count must be a positive integer");
  }
  const numerator = Math.sqrt(1 - 0.81 ** count);
  const denominator = 1 - 0.9 ** count;
  return ((numerator / denominator - 1) / (Math.sqrt(19) - 1)) * 1200;
}

export function adjustLowRating(value) {
  return value <= 400 ? 400 / Math.exp((400 - value) / 400) : value;
}

export function calculateRating(performances) {
  if (performances.length === 0) return 0;
  let weighted = 0;
  let weights = 0;
  for (const performance of performances) {
    weighted = 2 ** (Number(performance) / 800) + 0.9 * weighted;
    weights = 1 + 0.9 * weights;
  }
  const raw = 800 * Math.log2(weighted / weights) - participationPenalty(performances.length);
  return Math.floor(adjustLowRating(raw) + 0.5);
}

export function algorithmHistory(history) {
  return history
    .filter((item) => item.IsRated && Number(item.Division ?? 0) === 0)
    .sort((a, b) => new Date(a.StartTime) - new Date(b.StartTime));
}

export function recalculateHistory(history) {
  const performances = [];
  return algorithmHistory(history).map((item) => {
    performances.push(Number(item.Performance));
    const recalculated = calculateRating(performances);
    return {
      ...item,
      RecalculatedRating: recalculated,
      Difference: recalculated - Number(item.NewRating),
      IsRecalculationPeriod: new Date(item.StartTime) >= new Date(RECALC_START),
    };
  });
}

export function applyRecalculatedData(history, records) {
  const byContest = new Map(records.map((record) => [record.c, record]));
  return algorithmHistory(history).map((item) => {
    const contestId = String(item.ContestScreenName).split(".")[0];
    const record = byContest.get(contestId);
    const isPeriod = new Date(item.StartTime) >= new Date(RECALC_START);
    return {
      ...item,
      RecalculatedRating: record ? Number(record.r) : Number(item.NewRating),
      RecalculatedPerformance: record ? Number(record.p) : Number(item.Performance),
      RecalculatedInnerPerformance: record ? Number(record.i) : Number(item.InnerPerformance),
      Difference: record ? Number(record.r) - Number(item.NewRating) : 0,
      PerformanceDifference: record ? Number(record.p) - Number(item.Performance) : 0,
      IsRecalculationPeriod: isPeriod,
      HasRecalculatedData: Boolean(record),
    };
  });
}

export function ratingColor(rating) {
  if (rating >= 3200) return "#e7e7e7";
  if (rating >= 2800) return "#ef4444";
  if (rating >= 2400) return "#f59e0b";
  if (rating >= 2000) return "#eab308";
  if (rating >= 1600) return "#3b82f6";
  if (rating >= 1200) return "#22d3ee";
  if (rating >= 800) return "#22c55e";
  if (rating >= 400) return "#a16207";
  return "#94a3b8";
}

