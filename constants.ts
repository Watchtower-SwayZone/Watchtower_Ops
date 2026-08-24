/**
 * @license
 * SPDX-License-Identifier: Apache-2.0
 */

// Centralized magic-number/timing constants used across App.tsx and components.
// Keeping these in one place avoids silently-duplicated/inconsistent values.

// --- Network timeouts ---
export const DEFAULT_FETCH_TIMEOUT_MS = 15000;
export const HEALTH_CHECK_TIMEOUT_MS = 5000;
export const LONG_OPERATION_TIMEOUT_MS = 30000; // Gemini analysis, diagnostics, mesh-sync

// --- UI transient message durations ---
export const SUCCESS_MESSAGE_DISPLAY_MS = 3000;
export const ERROR_MESSAGE_DISPLAY_MS = 5000;
export const SANDBOX_SYNC_STEP_MIN_MS = 350;
export const SANDBOX_SYNC_STEP_JITTER_MS = 250;
export const AUTO_SYNC_STARTUP_DELAY_MS = 1200;

// --- Content limits ---
export const MAX_EXTRACTED_CONTENT_CHARS = 3000;
export const MAX_FILE_SIZE_BYTES = 1_000_000_000; // 1GB safety cap
export const DEFAULT_FALLBACK_FILE_SIZE_BYTES = 12000;
export const DISCORD_MESSAGE_CHAR_LIMIT = 1900; // stay under Discord's 2000 hard limit

// --- App state limits ---
export const MAX_LOG_ENTRIES = 100;

// --- Background activity ticker ---
export const BACKGROUND_LOG_INTERVAL_MS = 10000;

// --- LastSyncIndicator refresh cadence thresholds (seconds) ---
export const SYNC_FRESH_THRESHOLD_SEC = 60;
export const SYNC_RECENT_THRESHOLD_SEC = 300;
export const SYNC_TICK_FAST_MS = 1000;
export const SYNC_TICK_MEDIUM_MS = 10000;
export const SYNC_TICK_SLOW_MS = 30000;

// --- Retry / backoff (shared by frontend retry helper) ---
export const DEFAULT_RETRY_ATTEMPTS = 3;
export const DEFAULT_RETRY_BASE_DELAY_MS = 500;
export const DEFAULT_RETRY_MAX_DELAY_MS = 8000;
