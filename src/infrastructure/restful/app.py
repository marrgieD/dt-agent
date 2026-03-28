from src.infrastructure.restful.app_request import AppRequest
from src.infrastructure.restful.app_response import AppResponse


def handle(request: AppRequest) -> AppResponse:
    return AppResponse(ok=True, data=request.payload)


