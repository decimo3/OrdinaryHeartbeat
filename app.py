''' Script to register heartbeat log from applications, worksheets and dashboards '''
import logging
from flask import Flask, request
from dba import Database
from jwt import Heartbeat
from chk import heartbeat_validate

app = Flask(__name__)

logging.basicConfig(
    filename='heartbeat.log',
    level=logging.DEBUG,
    format='%(asctime)s %(levelname)s: %(message)s [em %(pathname)s:%(lineno)d]'
)

@app.get('/')
def retrieve():
    heartbeat_validate()
    page = request.args.get('page', default = 1, type = int)
    with Database() as database:
        return database.retrieve_heartbeat(page)

@app.post('/')
def register():
    json_data = request.get_json()
    if (
        not request.remote_addr or
        not json_data.get('created_at') or
        not json_data.get('created_by') or
        not json_data.get('creator_ver')
    ):
        return 'One or more info are not sent!', 400
    heartbeat = Heartbeat(
        identifier=0,
        creator_ip=request.remote_addr,
        created_at=json_data['created_at'],
        created_by=json_data['created_by'],
        creator_ver=json_data['creator_ver'],
        is_start=json_data.get('is_start', True)
    )
    with Database() as database:
        database.register_heartbeat(heartbeat)
    app.logger.info(heartbeat)
    return 'OK', 201

@app.errorhandler(Exception)
def handle_exception(e):
    # Grava o erro e a stack trace completa no arquivo erro_500.log
    app.logger.error("Exceção não tratada capturada:", exc_info=e)
    return "Erro interno no servidor. Verifique com o administrador", 500
