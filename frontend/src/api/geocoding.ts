import { apiClient } from "./client";

export interface SelectedLocation {
    latitude: number;
    longitude: number;
    display_name: string;
}

export async function reverseGeocode(
    latitude: number,
    longitude: number
): Promise<SelectedLocation> {
    const response = await apiClient.post<SelectedLocation>(
        "/geocode/reverse/",
        {
            latitude,
            longitude,
        }
    );

    return response.data;
}