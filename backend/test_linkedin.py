import asyncio, httpx

API_KEY = "AIzaSyAxo0Eo-Q3TOoeMdZeqi-viCqf-IaJXzn4"
CX = "d6d531b5b63f54e4a"


async def test():
    async with httpx.AsyncClient(timeout=10.0) as client:

        # Testa a chave com Custom Search API
        print("=== Custom Search API ===")
        r = await client.get(
            "https://www.googleapis.com/customsearch/v1",
            params={"key": API_KEY, "cx": CX, "q": "test", "num": 1},
        )
        print(f"Status: {r.status_code}")
        data = r.json()
        if "error" in data:
            print(f"Erro: {data['error']['message']}")
            print(f"Reason: {data['error']['errors'][0]['reason']}")
        else:
            print("API funcionando!")
            print(f"Total resultados: {data.get('searchInformation', {}).get('totalResults')}")

        # Verifica se a chave em si é válida (qualquer API pública)
        print("\n=== Validade da chave ===")
        r2 = await client.get(
            "https://www.googleapis.com/discovery/v1/apis",
            params={"key": API_KEY},
        )
        print(f"Chave válida: {r2.status_code == 200}")

asyncio.run(test())
