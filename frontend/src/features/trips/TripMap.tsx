import { Fragment, useEffect, useMemo, useState } from "react";
import WeatherHeatmap from "./WeatherHeatmap";
import {
    MapContainer,
    TileLayer,
    Polyline,
    CircleMarker,
    Popup,
    useMap,
} from "react-leaflet";

import {
    latLngBounds,
    type LatLngTuple,
} from "leaflet";

import type {
    AnalyzedRoute,
    RiskLevel,
} from "../../types/trip";

import "./TripMap.css";

interface TripMapProps {
    routes: AnalyzedRoute[];
    recommendedRouteId: number | null;
    departureTime: string;
    loadWeight: number;
}

const RISK_COLORS: Record<RiskLevel, string> = {
    low: "#16a34a",
    moderate: "#ca8a04",
    high: "#ea580c",
    severe: "#dc2626",
    no_travel: "#7f1d1d",
    unknown: "#64748b",
};

function FitRouteBounds({
    positions,
}: {
    positions: LatLngTuple[];
}) {
    const map = useMap();

    useEffect(() => {
        if (positions.length > 0) {
            map.fitBounds(latLngBounds(positions), {
                padding: [40, 40],
                maxZoom: 12,
            });
        }
    }, [map, positions]);

    return null;
}

export default function TripMap({
    routes,
    recommendedRouteId,
    departureTime,
    loadWeight,
}: TripMapProps) {
    const [forecastHour, setForecastHour] = useState(0);

    const selectedForecastTime = new Date(
        new Date(departureTime).getTime() +
        forecastHour * 60 * 60 * 1000
    );

    const routePositions = useMemo<LatLngTuple[]>(
        () =>
            routes.flatMap((route) =>
                route.geometry.coordinates.map(
                    ([longitude, latitude]) =>
                        [latitude, longitude] as LatLngTuple
                )
            ),
        [routes]
    );

    return (
        <section className="trip-map-section">
            <h2>Route Map</h2>

            <div className="forecast-control">
                <div className="forecast-header">
                    <strong>Weather Forecast</strong>
                    <span>+{forecastHour} hours</span>
                </div>

                <input
                    type="range"
                    min="0"
                    max="48"
                    step="1"
                    value={forecastHour}
                    onChange={(event) =>
                        setForecastHour(Number(event.target.value))
                    }
                />

                <div className="forecast-range-labels">
                    <span>Departure (0h)</span>
                    <span>48 hours</span>
                </div>

                <p>
                    Selected time:{" "}
                    {selectedForecastTime.toLocaleString()}
                </p>
            </div>

            <div className="trip-map">
                <MapContainer
                    center={routePositions[0] ?? [0, 0]}
                    zoom={6}
                    scrollWheelZoom={true}
                    style={{ height: "100%", width: "100%" }}
                >
                    <TileLayer
                        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
                        url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
                    />

                    <WeatherHeatmap
                        routes={routes}
                        departureTime={departureTime}
                        forecastHour={forecastHour}
                        loadWeight={loadWeight}
                    />

                    <FitRouteBounds positions={routePositions} />

                    {routes.map((route) => {
                        const positions = route.geometry.coordinates.map(
                            ([longitude, latitude]) =>
                                [latitude, longitude] as LatLngTuple
                        );

                        const isRecommended =
                            route.route_id === recommendedRouteId;

                        const routeColor = isRecommended
                            ? "#16a34a"
                            : route.route_id === 1
                                ? "#2563eb"
                                : route.route_id === 2
                                    ? "#9333ea"
                                    : "#d97706";

                        return (
                            <Fragment key={route.route_id}>
                                <Polyline
                                    positions={positions}
                                    pathOptions={{
                                        color: routeColor,
                                        weight: isRecommended ? 6 : 4,
                                        opacity: 0.85,
                                    }}
                                />

                                {route.checkpoints.map((checkpoint) => (
                                    <CircleMarker
                                        key={`${route.route_id}-${checkpoint.checkpoint_id}`}
                                        center={[
                                            checkpoint.latitude,
                                            checkpoint.longitude,
                                        ]}
                                        radius={8}
                                        pathOptions={{
                                            color: "#ffffff",
                                            weight: 2,
                                            fillColor:
                                                RISK_COLORS[checkpoint.risk.level],
                                            fillOpacity: 1,
                                        }}
                                    >
                                        <Popup>
                                            <strong>
                                                Route {route.route_id} — Checkpoint{" "}
                                                {checkpoint.checkpoint_id}
                                            </strong>

                                            <p>
                                                Distance: {checkpoint.distance_miles} miles
                                            </p>

                                            <p>
                                                ETA:{" "}
                                                {new Date(checkpoint.eta).toLocaleString()}
                                            </p>

                                            <p>
                                                Risk: {checkpoint.risk.level}
                                            </p>

                                            <p>
                                                Wind: {checkpoint.weather.wind_mph ?? "Unknown"} mph
                                            </p>

                                            <p>
                                                Rain: {checkpoint.weather.rain_in_hr ?? "Unknown"} in/hr
                                            </p>

                                            <p>
                                                Snow: {checkpoint.weather.snow_in_hr ?? "Unknown"} in/hr
                                            </p>
                                        </Popup>
                                    </CircleMarker>
                                ))}
                            </Fragment>
                        );
                    })}
                </MapContainer>
            </div>

            <div className="map-legend">
                <strong>Weather risk:</strong>

                {Object.entries(RISK_COLORS).map(([level, color]) => (
                    <span className="map-legend-item" key={level}>
                        <span
                            className="map-legend-dot"
                            style={{ backgroundColor: color }}
                        />
                        {level.replace("_", " ")}
                    </span>
                ))}
            </div>

            <div className="map-route-legend">
                <span>Green: Recommended route</span>
                <span>Blue/Purple: Alternative routes</span>
            </div>
        </section>
    );
}
