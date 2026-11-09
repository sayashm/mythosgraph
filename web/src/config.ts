/** Only the local Docker build enables requests to the answer service. */
export const LIVE_MODE = import.meta.env.MODE === "live";
