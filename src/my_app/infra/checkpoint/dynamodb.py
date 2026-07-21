from langgraph_checkpoint_dynamodb.saver import DynamoDBSaver

from my_app.config import Settings


def build_dynamodb_saver(settings: Settings) -> DynamoDBSaver:
    client_config: dict = {"region_name": settings.aws_region}
    if settings.dynamodb_endpoint_url:
        client_config["endpoint_url"] = settings.dynamodb_endpoint_url

    return DynamoDBSaver(
        checkpoints_table_name=settings.dynamodb_checkpoints_table,
        writes_table_name=settings.dynamodb_writes_table,
        client_config=client_config,
    )
