# src/pipelines/pipeline_a/graph_ingest.py
import os
import time

from neo4j import GraphDatabase

URI = "bolt://localhost:7687"
USER = "neo4j"


def _neo4j_driver():
    password = os.environ.get("NEO4J_PASSWORD")
    if not password:
        raise RuntimeError("Set NEO4J_PASSWORD before connecting to Neo4j.")
    return GraphDatabase.driver(URI, auth=(USER, password))

def check_existing_twin(model_number):
    start_time = time.time()
    query = "MATCH (mod:Model {number: $model_number})<-[:IDENTIFIED_BY]-(m:Machine) RETURN m.has_twin AS has_twin, m.name AS name"
    
    with _neo4j_driver() as driver:
        with driver.session() as session:
            result = session.run(query, model_number=model_number).single()
            elapsed_time = round(time.time() - start_time, 4)
            
            if result and result.get("has_twin") is True:
                print(f"[{elapsed_time}s] TWIN FOUND: Reusing existing twin for {result['name']}!")
                return True
            print(f"[{elapsed_time}s] NO TWIN FOUND: Triggering 3D reconstruction pipeline...")
            return False

def ingest_pipeline_a_data(machine_name, model_number, manufacturer, specs_dict):
    cypher_query = """
    MERGE (m:Machine {name: $machine_name})
    SET m.has_twin = false,
        m.voltage = $voltage,
        m.ocr_confidence = $ocr_confidence,
        m.doc_source = $doc_source,
        m.weight = $weight,
        m.dimensions = $dimensions,
        m.footprint = $footprint,
        m.horsepower = $horsepower,
        m.arbor_speed = $arbor_speed,
        m.blade_size = $blade_size,
        m.max_depth_90 = $max_depth_90,
        m.max_depth_45 = $max_depth_45,
        m.sound_rating = $sound_rating,
        m.country_of_origin = $origin
        
    MERGE (mod:Model {number: $model_number})
    MERGE (mfg:Manufacturer {name: $manufacturer})
    
    MERGE (m)-[r1:IDENTIFIED_BY]->(mod)
    MERGE (m)-[r2:MANUFACTURED_BY]->(mfg)
    
    RETURN m, mod, mfg
    """
    
    with _neo4j_driver() as driver:
        with driver.session() as session:
            session.run(
                cypher_query, 
                machine_name=machine_name,
                model_number=model_number,
                manufacturer=manufacturer,
                voltage=specs_dict.get("voltage", "Standard"),
                ocr_confidence=specs_dict.get("ocr_confidence", 100.0),
                doc_source=specs_dict.get("doc_source", "ds.html"),
                weight=specs_dict.get("weight", "N/A"),
                dimensions=specs_dict.get("dimensions", "N/A"),
                footprint=specs_dict.get("footprint", "N/A"),
                horsepower=specs_dict.get("horsepower", "N/A"),
                arbor_speed=specs_dict.get("arbor_speed", "N/A"),
                blade_size=specs_dict.get("blade_size", "N/A"),
                max_depth_90=specs_dict.get("max_depth_90", "N/A"),
                max_depth_45=specs_dict.get("max_depth_45", "N/A"),
                sound_rating=specs_dict.get("sound_rating", "N/A"),
                origin=specs_dict.get("origin", "N/A")
            )
            print(f"Successfully ingested comprehensive node network and specs for {machine_name}.")