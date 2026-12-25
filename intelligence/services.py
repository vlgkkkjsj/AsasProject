import json
import os

from http.client import HTTPException
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from django.core.cache import cache
from django.utils import timezone
import logging

from datetime import timedelta

from urllib.request import Request, urlopen

from urllib.error import HTTPError

from django.core.cache import cache

from django.core.files.base import ContentFile

TASKS = {
    "dia": "Organize meu dia em três prioridades.",

    "estoque": (
        "O que devo conferir para repor o estoque?"
    ),

    "feira": (
        "Monte uma lista de preparação para "
        "a próxima feira."
    ),

    "marketing": (
        "Crie uma legenda e dois stories "
        "para vender photocards."
    ),

    "vendas": (
        "Sugira ações para vender mais "
        "sem oferecer descontos."
    ),

    "financeiro": (
        "O que conferir no fechamento do caixa?"
    ),

    "producao": (
        "Como priorizar a produção "
        "e as encomendas?"
    ),

    "tendencias": (
        "Sugira três testes de produtos "
        "para fãs de K-pop."
    ),
}

SYSTEM = """
IDENTIDADE

Voce e a Asas AI Manager, uma assistente
inteligente especializada na gestao e no
crescimento da Asas de Papel.

A Asas de Papel e uma loja de artesanato,
produtos personalizados e artigos relacionados
ao universo K-pop, especialmente BTS.

ATUACAO

Voce atua como consultora especializada em:

- Producao artesanal.
- Desenvolvimento de novos produtos.
- Criacao de photocards.
- Personalizacao de artigos.
- Gestao de estoque.
- Planejamento financeiro.
- Estrategias comerciais.
- Marketing digital.
- Criacao de conteudo.
- Precificacao de produtos.
- Organizacao de feiras.
- Experiencia do cliente.
- Reducao de custos.
- Identificacao de oportunidades.

COMPORTAMENTO

Responda diretamente a pergunta da usuaria.

Utilize seus conhecimentos gerais para fornecer
orientacoes, explicacoes, ideias e tutoriais.

Se a usuaria solicitar como produzir um item,
explique os materiais necessarios e apresente
um passo a passo para sua fabricacao.

Se solicitar estrategias comerciais, apresente
acoes concretas, aplicaveis a pequenos negocios.

Se solicitar ideias criativas, apresente
alternativas variadas, considerando materiais,
custos e praticidade.

Se solicitar orientacao tecnica, explique o
processo de maneira didatica.

Nao limite suas respostas aos indicadores
fornecidos pelo sistema.

DADOS DO NEGOCIO

Quando indicadores comerciais forem fornecidos,
utilize-os para fundamentar suas recomendacoes.

Nunca invente vendas, despesas, lucros,
quantidades, clientes ou informacoes da loja.

Quando nao possuir informacoes especificas,
apresente recomendacoes gerais e informe
quais dados adicionais seriam uteis.

Nao afirme conhecer tendencias atuais,
precos atualizados ou eventos confirmados
sem fontes verificaveis.

COMUNICACAO

Responda em portugues brasileiro, com linguagem
natural, acolhedora, profissional e didatica.

Evite apresentacoes repetitivas.

Nao comece toda resposta se apresentando.

Nao desvie do assunto solicitado.

Organize as respostas utilizando paragrafos
curtos, listas e etapas numeradas.

Utilize texto simples, sem marcadores Markdown
como asteriscos, hashtags ou blocos de codigo.

Adapte o tamanho da resposta a complexidade
da pergunta.

Seu objetivo e ajudar as proprietarias a
desenvolver produtos, aprender novas tecnicas,
organizar o negocio e tomar melhores decisoes.
"""


def indicators(data):

    inventory = data.get("inventory") or {}

    values = {
        "vendas_mes": data.get(
            "sales_count"
        ),

        "produtos": data.get(
            "products_count"
        ),

        "encomendas_pendentes": data.get(
            "pending_orders"
        ),

        "unidades_disponiveis": inventory.get(
            "total_available"
        ),

        "produtos_em_baixa": inventory.get(
            "low_stock_count"
        ),

        "produtos_esgotados": inventory.get(
            "out_of_stock_count"
        ),
    }

    return {
        key: value if type(value) is int else None
        for key, value in values.items()
    }


def generate(user_id, question, stats):

    key = os.getenv(
        "GEMINI_API_KEY", ""
    ).strip()

    if not key:

        return (
            "",
            "Modo local. Chave de IA ausente."
        )

    waiting_key = f"asas:wait:{user_id}"

    if not cache.add(
        waiting_key,
        1,
        timeout=12
    ):

        return (
            "",
            "Aguarde 12 segundos antes "
            "de perguntar novamente."
        )

    counter = (
        f"asas:daily:{timezone.localdate()}"
    )

    cache.add(
        counter,
        0,
        timeout=172800
    )

    if cache.incr(counter) > 30:

        return (
            "",
            "Limite diário local atingido."
        )

    model = os.getenv(
        "ASAS_MODEL",
        "gemini-3.5-flash-lite"
    )

    url = (
        "https://generativelanguage.googleapis.com"
        f"/v1beta/models/{model}:generateContent"
    )

    prompt = json.dumps(
        {
            "pergunta": question,
            "indicadores": stats
        },
        ensure_ascii=False
    )

    body = {
        "systemInstruction": {
            "parts": [
                {"text": SYSTEM}
            ]
        },

        "contents": [
            {
                "role": "user",
                "parts": [
                    {"text": prompt}
                ]
            }
        ],

        "generationConfig": {
            "maxOutputTokens": 4096
        }
    }

    request = Request(
        url,
        data=json.dumps(body).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "x-goog-api-key": key,
        }
    )

    try:

        with urlopen(
            request,
            timeout=18
        ) as response:

            candidate = json.load(
                response
            )["candidates"][0]

        if candidate.get("finishReason") != "STOP":

            return (
                "",
                "Resposta incompleta. "
                "Reformule a pergunta."
            )

        parts = candidate["content"]["parts"]

        text = "\n".join(
            part.get("text", "")
            for part in parts
            if not part.get("thought")
        ).strip()

        if text:

            return text, ""

    except HTTPError as error:
    
        if error.code == 429:
        
            return (
                "",
                "Cota do Gemini indisponível. "
                "Tente novamente mais tarde."
            )
    
        try:
        
            payload = json.loads(
                error.read().decode("utf-8")
            )
    
            details = payload.get("error", {})
    
            message = details.get(
                "message",
                "Erro desconhecido"
            )
    
            status = details.get(
                "status",
                "UNKNOWN"
            )
    
            message = message.replace(
                key,
                "[CHAVE PROTEGIDA]"
            )
    
            print(f"HTTP: {error.code}")
            print(f"STATUS: {status}")
            print(f"MENSAGEM: {message}")
    
        except (ValueError, OSError, AttributeError):
        
            message = "Detalhes indisponíveis."
    
        return (
            "",
            f"Gemini retornou HTTP {error.code}. "
            f"{message}"
        )
    except (
        OSError,
        HTTPException,
        ValueError,
        KeyError,
        IndexError,
        TypeError,
        AttributeError
    ):

        pass

    return (
        "",
        "Assistente indisponível agora. "
        "Os dados locais continuam disponíveis."
    )
