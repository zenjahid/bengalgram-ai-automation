from dataclasses import asdict
from exa_py import Exa
from dotenv import load_dotenv
from datetime import datetime, timedelta
import os

load_dotenv()

EXCLUDED_DOMAINS_FOR_BIASNESS=[
    "en.prothomalo.com",
    "en.ittefaq.com.bd"
]

BD_DOMAINS = [
     "thedailystar.net", "daily-sun.com", "tbsnews.net",
    "unb.com.bd",  "bssnews.net", "en.ntvbd.com",
    "dhakatribune.com", "thefinancialexpress.com.bd", "newagebd.net",
    "bdnews24.com", "en.bd-pratidin.com", "thebangladeshtoday.com",
    "theindependentbd.com", "observerbd.com", "bangladeshpost.net",
    "dailyasianage.com", "dhakacourier.com.bd", "bd24live.com",
    "sylhetmirror.com", "thedhakatimes.com", "jugantor.com",
    "banglatribune.com", "samakal.com", "jagonews24.com", "risingbd.com",
    "bangla.bdnews24.com", "dailynayadiganta.com", "bd-pratidin.com",
    "mzamin.com", "bonikbarta.net", "deshrupantor.com", "dailyjanakantha.com",
    "bhorerkagoj.com", "dailyinqilab.com", "sangbad.net.bd", "ntvbd.com",
    "alokitobangladesh.com", "dainikbangla.com.bd", "dhakapost.com",
    "sarabangla.net", "maasranga.tv", "dbcnews.tv", "itvbd.com",
    "ajkerpatrika.com", "dailysangram.com", "dainikamadershomoy.com",
    "rtvonline.com", "channelionline.com", "ekattor.tv", "banglavision.tv",
    "news24bd.tv", "unb.com.bd/bangla", "bssnews.net/bangla",
    "bbc.com/bengali", "dw.com/bn", "voabangla.com", "barta24.com",
    "coxsbazarnews.com", "dailysylhet.com", "sylhetexpress.net",
    "khulnagazette.com", "barishaltimes.com", "narayanganjtimes.com",
    "techshohor.com", "ekushey-tv.com", "arthosuchak.com", "sharebiz.net",
    "dhakatimes24.com", "ctgtimes.com", "gramerkagoj.com",
    "comillarkagoj.com", "netrokona24.com",
]


def exa_ai_fetch_news(
    api_key: str | None = None,
    query: str = "Latest news in Bangladesh",
    num_results: int = 100,
    user_location: str = "BD",
) -> dict:
    if api_key is None:
        api_key = os.getenv("EXA_AI_API")
    if not api_key:
        raise ValueError("EXA_AI_API not found in env and no api_key provided")

    exa = Exa(api_key)

    result = exa.search(
        query,
        category="news",
        include_domains=BD_DOMAINS,
        num_results=num_results,
        type="auto",
        user_location=user_location,
        contents={"highlights": True},
    )

    raw = asdict(result)

    results = [
        {k: v for k, v in r.items() if k in ("id", "url", "title", "published_date", "highlights", "image")}
        for r in raw.get("results", [])
    ]

    # Remove articles older than 3 days or with null published_date
    cutoff = datetime.utcnow() - timedelta(days=3)
    filtered = []
    for r in results:
        pub = r.get("published_date")
        if not pub:
            continue
        try:
            dt = datetime.fromisoformat(pub.replace("Z", "+00:00")).replace(tzinfo=None)
            if dt < cutoff:
                continue
        except (ValueError, TypeError):
            continue
        filtered.append(r)

    return {
        "results": filtered,
        "cost_dollars": raw.get("cost_dollars"),
    }
