import { useState } from "react";

import {
    MapContainer,
    TileLayer,
    CircleMarker,
    useMapEvents,
} from "react-leaflet";

import {
    reverseGeocode,
    type SelectedLocation,
} from "../../api/geocoding";

import "leaflet/dist/leaflet.css";
import "./LocationPicker.css";

interface LocationPickerProps {
    title: string;
    onSelect: (location: SelectedLocation) => void;
    onClose: () => void;
}

interface MapClickHandlerProps {
    onClick: (lat: number, lng: number) => void;
}

function MapClickHandler({ onClick }: MapClickHandlerProps) {
    useMapEvents({
        click(event) {
            onClick(event.latlng.lat, event.latlng.lng);
        },
    });

    return null;
}

export default function LocationPicker({
    title,
    onSelect,
    onClose,
}: LocationPickerProps) {
    const [position, setPosition] = useState<
        [number, number] | null
    >(null);

    const [loading, setLoading] = useState(false);
    const [error, setError] = useState("");

    async function confirmLocation() {
        if (!position) return;

        setLoading(true);
        setError("");

        try {
            const location = await reverseGeocode(
                position[0],
                position[1]
            );

            onSelect(location);
        } catch {
            setError(
                "Unable to retrieve the address. Please try again."
            );
        } finally {
            setLoading(false);
        }
    }

    return (
        <div className="location-picker-overlay">
            <div className="location-picker-modal">
                <div className="location-picker-header">
                    <h2>{title}</h2>

                    <button
                        type="button"
                        onClick={onClose}
                    >
                        Close
                    </button>
                </div>

                <p>Click on the map to select a location.</p>

                <MapContainer
                    center={[40.758, -73.9855]}
                    zoom={11}
                    style={{
                        height: "400px",
                        width: "100%",
                    }}
                >
                    <TileLayer
                        attribution="&copy; OpenStreetMap contributors"
                        url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
                    />

                    <MapClickHandler
                        onClick={(lat, lng) => {
                            if (loading) return;

                            setPosition([lat, lng]);
                            setError("");
                        }}
                    />

                    {position && (
                        <CircleMarker
                            center={position}
                            radius={9}
                            pathOptions={{
                                color: "white",
                                fillColor: "#0f766e",
                                fillOpacity: 1,
                                weight: 3,
                            }}
                        />
                    )}
                </MapContainer>

                {position && (
                    <p>
                        Selected: {position[0].toFixed(6)},
                        {" "}
                        {position[1].toFixed(6)}
                    </p>
                )}

                {error && (
                    <p className="location-picker-error">
                        {error}
                    </p>
                )}

                <div className="location-picker-actions">
                    <button
                        type="button"
                        onClick={onClose}
                    >
                        Cancel
                    </button>

                    <button
                        type="button"
                        disabled={!position || loading}
                        onClick={confirmLocation}
                    >
                        {loading
                            ? "Finding address..."
                            : "Confirm Location"}
                    </button>
                </div>
            </div>
        </div>
    );
}