import json
from dataclasses import dataclass
import sys

import numpy as np
import math
import station as station_module
from station import Station
from country_codes import country_codes

def read_routes_from_file() -> dict[int, list[int]]:
    with open("routes.json") as f:
        data = json.load(f)
    return data["routes"]

def search_station(stations: dict[int, Station]) -> int:
    codes = []
    for station in stations.values():
        if station.country_code not in codes:
            codes.append(station.country_code)
    for i, code in enumerate(codes):
        s = f"{code} {country_codes[code]}"
        print(s.ljust(20, " "), end="")
        if i % 2 == 1:
            print()
    start_country = input('Vilket land vill du starta i? Ange landskod: ').strip()
    stations_in_country = [station for station in stations.values() if station.country_code == start_country]
    for station in stations_in_country:
        print(station.name)
    start_station = input('Vilken station vill du starta i? Ange stationens namn: ').strip()
    return next(station for station in stations.values() if station.name == start_station).id

def transfer_trains():
    number_of_transfers = int(input('Hur många byten vill du göra? '))
    return number_of_transfers

def number_of_suggestions():
    number_of_suggestions = int(input('Hur många förslag vill du ha? '))
    return number_of_suggestions

def filter_destinations():
    filter = int(input('Vad vill du filtrera dina resultat efter? Ange 1 för befolkning och 2 för fågelavstånd: '))
    if filter == 1:
        return "population"
    elif filter == 2:
        return "distance"

def station_distance(station1: Station, station2: Station) -> float:
    R = 6371
    delta_lat = math.radians(station2.latitude - station1.latitude)
    delta_lon = math.radians(station2.longitude - station1.longitude)
    a = math.sin(delta_lat/2)**2 + math.cos(math.radians(station1.latitude)) * math.cos(math.radians(station2.latitude)) * math.sin(delta_lon/2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
    return R * c

def sort_destinations(destinations: list[Station], filter: str, start_station: Station) -> list[Station]:
    if filter == "population":
        return sorted(destinations, key=lambda station: station.population, reverse=True)
    elif filter == "distance":
        return sorted(destinations, key=lambda station: station_distance(station, start_station), reverse=True)



def main():
    stations = station_module.read_stations_from_file()
    routes = read_routes_from_file()

    stations_list = [id for id in stations.keys()]
    stations_list.sort()

    id_to_index: dict[int, int] = dict()
    for i, id in enumerate(stations_list):
        id_to_index[id] = i

    matrix = np.zeros((len(stations), len(stations)), dtype=int)

    for i, station_id in enumerate(stations_list):
        for j, other_id in enumerate(stations_list):
            if other_id in routes[f"{station_id}"] or station_id in routes[f"{other_id}"]:
                matrix[i, j] = 1
   
    start_station_id = search_station(stations)

    v = np.zeros(len(stations), dtype=int)
    v[id_to_index[start_station_id]] = 1

    amount_of_transfers = transfer_trains()
    possible_destinations = np.linalg.matrix_power(matrix, amount_of_transfers+1) @ v

    filter_type = filter_destinations()

    possible_destinations_stations = []
    for i, col in enumerate(possible_destinations):
        if col != 0:
            possible_destinations_stations.append(stations[stations_list[i]])
    

    possible_destinations_stations = sort_destinations(
        possible_destinations_stations,
        filter_type,
        stations[start_station_id]
    )

    num = number_of_suggestions()
    
    possible_destinations_stations = possible_destinations_stations[:num]
    
    print("Möjliga destinationer: ")
    
    count = 0
    for i, s in enumerate(possible_destinations_stations):
        print(s.name)
        count += 1
    if count > 0:
        print("Antal destinationer: ", count)
    else:
        print("Det finns tyvärr inte möjliga destinationer. ")
        sys.exit()
    

    visited = set()
    chosen_destination = input('Till vilken destination vill du ha ett reseförslag? ')
    chosen_destination = [station for station in stations.values() if station.name == chosen_destination][0]
    
    
    def find_route(current_station: Station, k: int) -> list[int]:
        if current_station.id == chosen_destination.id and k == 0:
            return []
        population = 0
        best_station: Station = None
        e_current_station = np.zeros(len(matrix), dtype = int)
        e_current_station[id_to_index[current_station.id]] = 1

        print("Hittar rutt från", current_station.name, "till", chosen_destination.name, "med exakt", k-1, "byten")

        for neighbor_index, element_value in enumerate(matrix @ e_current_station):
            #print(current_station.name, neighbor_index, element_value)
            if element_value == 0:
                continue
            neighbor_id = stations_list[neighbor_index]
            neighbor = stations[neighbor_id]
            e_neighbor = np.zeros(len(matrix), dtype = int)
            e_neighbor[neighbor_index] = 1
            if (np.linalg.matrix_power(matrix, k-1) @ e_neighbor)[id_to_index[chosen_destination.id]] != 0 and neighbor.population > population and neighbor_id not in visited:
                population = neighbor.population
                best_station = neighbor

        if best_station is None:
            for neighbor_index, element_value in enumerate(matrix @ e_current_station):
                #print(current_station.name, neighbor_index, element_value)
                if element_value == 0:
                    continue
                neighbor_id = stations_list[neighbor_index]
                neighbor = stations[neighbor_id]
                e_neighbor = np.zeros(len(matrix), dtype = int)
                e_neighbor[neighbor_index] = 1
                if (np.linalg.matrix_power(matrix, k-1) @ e_neighbor)[id_to_index[chosen_destination.id]] != 0 and neighbor.population > population:
                    population = neighbor.population
                    best_station = neighbor
    
        visited.add(best_station.id)
        current_station = best_station

        chosen_route = [best_station]
        chosen_route.extend(find_route(best_station, k-1))
        return chosen_route
        
    
    chosen_route: list[Station] = find_route(stations[start_station_id], amount_of_transfers + 1)
    for station in chosen_route:
        print(station.name)

if __name__ == "__main__":
    main()

