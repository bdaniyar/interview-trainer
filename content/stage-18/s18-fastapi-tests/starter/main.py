from fastapi.testclient import TestClient


def verify_orders(app, writer):
    raise NotImplementedError


if __name__ == "__main__":
    from fastapi import Depends, FastAPI, Header, HTTPException
    from pydantic import BaseModel, Field

    app = FastAPI()

    class Order(BaseModel):
        item_id: int = Field(gt=0)

    def writer():
        raise RuntimeError("Подмени хранилище")

    @app.post("/orders", status_code=201)
    def create(order: Order, save=Depends(writer), x_role: str | None = Header(None)):
        if x_role != "editor":
            raise HTTPException(403)
        save(order.item_id)
        return {"created": order.item_id}

    try:
        verify_orders(app, writer)
    except NotImplementedError:
        print("Допиши verify_orders и проверь три запроса.")
    else:
        print("Проверка завершилась без ошибок")
