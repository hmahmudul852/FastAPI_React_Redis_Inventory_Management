/**
 * Frontend API configuration.
 * Uses environment variables so the app can point to different backends (dev/staging/prod).
 * In Create React App, only variables prefixed with REACT_APP_ are exposed.
 */
export const INVENTORY_API_BASE =
  process.env.REACT_APP_INVENTORY_API_URL || "http://localhost:8000";
export const PAYMENT_API_BASE =
  process.env.REACT_APP_PAYMENT_API_URL || "http://localhost:8001";
