/**
 * Simple module-level trace store for sharing trace data between screens.
 * UploadScreen (and other screens) call addTraces() after API responses.
 * InsightsScreen calls getTraces() to display the full activity log.
 *
 * Also tracks per-document timing for the Wait Time Eliminated card.
 */

let traces = [];
let lastUploadStartTime = null;
let lastTransformEndTime = null;

export function addTraces(newTraces) {
  traces.push(...newTraces);
}

export function getTraces() {
  return [...traces];
}

export function clearTraces() {
  traces = [];
  lastUploadStartTime = null;
  lastTransformEndTime = null;
}

/** Call when an upload starts (before the API call) */
export function markUploadStart() {
  lastUploadStartTime = Date.now();
  lastTransformEndTime = null;  // Reset so we don't show stale time
}

/** Call when a transformation completes */
export function markTransformEnd() {
  lastTransformEndTime = Date.now();
}

/** Get the processing time in seconds for the most recent document flow */
export function getLastProcessingTime() {
  if (lastUploadStartTime && lastTransformEndTime && lastTransformEndTime > lastUploadStartTime) {
    return Math.round((lastTransformEndTime - lastUploadStartTime) / 100) / 10;
  }
  // Only show time if both start and end are set for the same flow
  return 0;
}
