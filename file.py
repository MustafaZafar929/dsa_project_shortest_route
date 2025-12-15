import streamlit as st
import csv
import math
import heapq

# --- Configuration ---
CSV_FILENAME = "pakistan_cities.csv"
CONNECTION_THRESHOLD_KM = 300  # Max distance to connect two cities

# --- 1. Math & Algorithm Functions ---

def haversine(lat1, lon1, lat2, lon2):
    """Calculates distance between two lat/lon points in km."""
    R = 6371.0  # Earth radius in km
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat/2)**2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon/2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
    return R * c

def dijkstra_algorithm(graph, start_node, end_node):
    """
    Finds the shortest path from start_node to end_node.
    Returns: (list_of_cities, total_distance)
    """
    # Priority Queue: (current_distance, city_name)
    queue = [(0, start_node)]
    
    # Track shortest distance found to each city
    distances = {city: float('inf') for city in graph}
    distances[start_node] = 0
    
    # Track path history
    previous_nodes = {}
    
    while queue:
        current_dist, current_city = heapq.heappop(queue)
        
        # Stop early if we reached the destination
        if current_city == end_node:
            break
        
        # Skip if we found a shorter way to this city already
        if current_dist > distances[current_city]:
            continue
        
        # Check neighbors
        for neighbor, weight in graph[current_city]:
            distance = current_dist + weight
            
            # If a shorter path is found
            if distance < distances[neighbor]:
                distances[neighbor] = distance
                previous_nodes[neighbor] = current_city
                heapq.heappush(queue, (distance, neighbor))
    
    # Reconstruct Path
    path = []
    current = end_node
    
    if distances[end_node] == float('inf'):
        return None, float('inf') # No path possible
    
    while current is not None:
        path.append(current)
        current = previous_nodes.get(current)
        
    return path[::-1], distances[end_node]

# --- 2. Data Loading (Streamlit Version) ---

@st.cache_data
def load_data_and_build_graph():
    cities = []
    try:
        with open(CSV_FILENAME, newline='', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            # Standardize column names
            reader.fieldnames = [name.strip() for name in reader.fieldnames]
            
            for row in reader:
                try:
                    # UPDATED: Using your specific column keys (city, lat, lng)
                    cities.append({
                        "name": row["city"].strip(),
                        "lat": float(row["lat"]),
                        "lon": float(row["lng"])
                    })
                except ValueError:
                    continue # Skip invalid rows
                except KeyError:
                    st.error("Error: CSV column names mismatch. Expecting: 'city', 'lat', 'lng'")
                    return [], {}

    except FileNotFoundError:
        st.error(f"Could not find '{CSV_FILENAME}'.")
        return [], {}

    if not cities:
        st.error("Dataset is empty.")
        return [], {}

    # Build Graph
    adj = {city["name"]: [] for city in cities}
    
    for i in range(len(cities)):
        for j in range(i + 1, len(cities)):
            u, v = cities[i], cities[j]
            dist = haversine(u["lat"], u["lon"], v["lat"], v["lon"])
            
            if dist <= CONNECTION_THRESHOLD_KM:
                adj[u["name"]].append((v["name"], dist))
                adj[v["name"]].append((u["name"], dist))
    
    return cities, adj

# --- 3. Streamlit Interface ---

def main():
    st.set_page_config(page_title="Route Planner", page_icon="📍")
    st.title("🇵🇰 Pakistan Route Planner")
    st.write("Find the shortest path between cities based on your dataset.")

    # Load Data
    city_data, graph = load_data_and_build_graph()

    if not city_data:
        st.stop()

    # Create Dropdowns
    city_names = sorted([c["name"] for c in city_data])
    
    col1, col2 = st.columns(2)
    with col1:
        start_city = st.selectbox("Start City", city_names)
    with col2:
        end_city = st.selectbox("End City", city_names, index=1)

    # Calculate Button
    if st.button("Find Shortest Path", type="primary"):
        if start_city == end_city:
            st.warning("Start and End cities are the same.")
        else:
            with st.spinner("Calculating..."):
                path, total_dist = dijkstra_algorithm(graph, start_city, end_city)
            
            if path:
                st.success("Route Found!")
                st.metric("Total Distance", f"{total_dist:.2f} km")
                st.write("### Route:")
                st.info(" ➡️ ".join(path))
            else:
                st.error(f"No path found between {start_city} and {end_city}.")
                st.caption(f"Try increasing the threshold (currently {CONNECTION_THRESHOLD_KM} km) in the code.")

if __name__ == "__main__":
    main()