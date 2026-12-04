
import { apiClient } from "./client";

import type {
    TripAnalysisRequest,
    TripAnalysisResponse,
} from "../types/trip";

export async function analyzeTrip(
    request: TripAnalysisRequest
): Promise<TripAnalysisResponse> {

    const response = await apiClient.post<TripAnalysisResponse>(
        "/analyze/",
        request,
        {
            timeout: 120000,
        }
    );

    return response.data;
}
