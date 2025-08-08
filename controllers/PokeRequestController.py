import json 
import logging

from fastapi import HTTPException
from models.PokeRequest import PokemonRequest
from utils.database import execute_query_json
from utils.AQueue import AQueue
from utils.ABlob import ABlob


# configurar el logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def select_pokemon_request( id: int ):
    try:
        query = "select * from pokequeue.requests where id = ?"
        params = [id]
        result = await execute_query_json( query , params )
        result_dict = json.loads(result)
        return result_dict
    except Exception as e:
        logger.error( f"Error selecting report request {e}" )
        raise HTTPException( status_code=500 , detail="Internal Server Error" )


async def update_pokemon_request( pokemon_request: PokemonRequest) -> dict:
    try:
        query = " exec pokequeue.update_poke_request ?, ?, ? "
        if not pokemon_request.url:
            pokemon_request.url = "";

        params = ( pokemon_request.id, pokemon_request.status, pokemon_request.url  )
        result = await execute_query_json( query , params, True )
        result_dict = json.loads(result)
        return result_dict
    except Exception as e:
        logger.error( f"Error updating report request {e}" )
        raise HTTPException( status_code=500 , detail="Internal Server Error" )


async def insert_pokemon_request( pokemon_request: PokemonRequest) -> dict:
    try:
        query = " exec pokequeue.create_poke_request ?, ?"
        params = [pokemon_request.pokemon_type, pokemon_request.sample_size]
        result = await execute_query_json( query , params, True )
        result_dict = json.loads(result)

        await AQueue().insert_message_on_queue( result )

        return result_dict
    except Exception as e:
        logger.error( f"Error inserting report reques {e}" )
        raise HTTPException( status_code=500 , detail="Internal Server Error" )


async def get_all_request() -> dict:
    query = """
        select 
            r.id as ReportId
            , s.description as Status
            , r.type as PokemonType
            , r.url 
            , r.created 
            , r.updated
        from pokequeue.requests r 
        inner join pokequeue.status s 
        on r.id_status = s.id 
    """
    result = await execute_query_json( query  )
    result_dict = json.loads(result)
    blob = ABlob()
    for record in result_dict:
        id = record['ReportId']
        record['url'] = f"{record['url']}?{blob.generate_sas(id)}"
    return result_dict

async def delete_pokemon_request(id: int) -> dict:
    try:
        #Verificar que el reporte existe en la base de datos
        select_query = "SELECT * FROM pokequeue.requests WHERE id = ?"
        select_params = [id]
        select_result = await execute_query_json(select_query, select_params)
        select_dict = json.loads(select_result)
        if not select_dict:
            logger.error(f"Report with id {id} not found in DB.")
            raise HTTPException(status_code=404, detail="Report not found in database.")

        # Eliminar el archivo CSV del contenedor en Azure Blob Storage
        blob = ABlob()
        blob_result = blob.delete_blob(id)
        if not blob_result["deleted"]:
            logger.error(f"Blob not deleted for id {id}: {blob_result['error']}")
            raise HTTPException(status_code=404, detail=blob_result["error"] or "Blob not found.")

        # Eliminar el registro del reporte en la tabla de Azure SQL DB
        delete_query = "DELETE FROM pokequeue.requests WHERE id = ?"
        delete_params = [id]
        try:
            delete_result = await execute_query_json(delete_query, delete_params, True)
            delete_dict = json.loads(delete_result)
        except Exception as db_e:
            logger.error(f"Database error deleting report id {id}: {db_e}")
            raise HTTPException(status_code=500, detail="Database error deleting report.")

        return {
            "deleted": True,
            "message": f"Report {id} deleted successfully."
        }
    except Exception as e:
        logger.error(f"Error deleting pokemon request {e}")
        raise HTTPException(status_code=500, detail="Internal Server Error")