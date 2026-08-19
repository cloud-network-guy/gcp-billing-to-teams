async def app(scope, receive, send):

    import json
    import traceback
    from main import main

    try:
        data = main()
        status = 200; content_type = "application/json"
        body = json.dumps(data)
    except Exception as e:
        status = 500; content_type = "text/plain"
        body = traceback.format_exc()

    if scope["type"] == "http":
        await send({
            "type": "http.response.start",
            'status': status,
            "headers": [(b"content-type", content_type.encode('utf-8'))],
        })
        await send({
            "type": "http.response.body",
            "body": body.encode('utf-8') if isinstance(body, str) else body,
        })


async def main():

    from hypercorn.asyncio import serve
    from hypercorn.config import Config

    config = Config()
    config.bind = ["127.0.0.1:8000"]
    await serve(app, config)

if __name__ == "__main__":

    from asyncio import run

    run(main())