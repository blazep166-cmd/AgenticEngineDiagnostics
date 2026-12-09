
"""Live directory retrieval and transparent, bounded service research. No LLM."""
import json
import math
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse


class DirectoryError(Exception):
    pass


def safe_url(value):
    if isinstance(value, str):
        parsed = urlparse(value)
        if parsed.scheme in ('http', 'https') and parsed.netloc and not parsed.username:
            return value
    return None


class PlacesDirectory:
    """Google Places Text Search (New). Key stays server-side."""
    endpoint = 'https://places.googleapis.com/v1/places:searchText'
    fields = ','.join('places.' + x for x in (
        'id', 'displayName', 'formattedAddress', 'businessStatus', 'types',
        'rating', 'userRatingCount', 'nationalPhoneNumber', 'websiteUri', 'googleMapsUri'
    ))

    def __init__(self, api_key):
        self.api_key = api_key.strip()

    def search(self, query):
        if not self.api_key:
            raise DirectoryError('Live search is not configured.')
        req = Request(self.endpoint, data=json.dumps({
            'textQuery': query, 'pageSize': 10, 'languageCode': 'en'
        }).encode(), headers={
            'Content-Type': 'application/json', 'X-Goog-Api-Key': self.api_key,
            'X-Goog-FieldMask': self.fields
        }, method='POST')
        try:
            with urlopen(req, timeout=12) as response:
                payload = json.load(response)
        except HTTPError as exc:
            raise DirectoryError(f'Directory request failed (HTTP {exc.code}). Check API access, billing and key restrictions.') from None
        except (URLError, TimeoutError, OSError, ValueError):
            raise DirectoryError('The directory could not be reached or returned invalid data.') from None
        if not isinstance(payload, dict) or not isinstance(payload.get('places', []), list):
            raise DirectoryError('Unexpected directory response.')
        return payload.get('places', [])


class ResearchAgent:
    """Search, filter, rank, expand search, and replan if an option is rejected."""
    def __init__(self, directory, plan, location):
        self.directory = directory
        self.plan = plan
        self.location = location.strip()
        self.goal = 'Identify reachable service providers for owner review.'
        self.trace = []
        self.errors = []
        self.candidates = {}
        self.excluded = set()
        self.attempted = set()
        self.status = 'ready'

    def queries(self, kind):
        if kind == 'transport':
            terms = ['vehicle towing roadside assistance', 'tow truck service']
        else:
            service = self.plan['service']
            primary = ('auto repair cooling system radiator diagnosis' if 'Cooling' in service
                       else 'auto repair engine oil pressure diagnosis' if 'oil-pressure' in service
                       else 'auto repair diagnostic mechanic')
            terms = [primary, 'general automotive repair shop']
        return [f'{term} near {self.location}' for term in terms]

    def score(self, candidate):
        # A transparent ranking heuristic, not reliability, suitability or availability.
        rating = candidate['rating']
        reviews = candidate['reviews']
        adjusted = (rating * reviews + 4.0 * 20) / (reviews + 20) if rating is not None else 3.0
        return round(adjusted + (0.3 if candidate['matched_primary'] else 0)
                     + (0.2 if candidate['phone'] else 0)
                     + (0.1 if candidate['website'] else 0), 3)

    def rank(self, kind):
        return sorted((x for (k, pid), x in self.candidates.items()
                       if k == kind and (k, pid) not in self.excluded),
                      key=lambda x: (-self.score(x), -x['reviews'], x['name']))

    def _collect(self, kind, query, primary):
        self.attempted.add((kind, query))
        self.trace.append(f'Searching directory: {query}')
        try:
            places = self.directory.search(query)
        except DirectoryError as exc:
            self.errors.append(str(exc))
            self.trace.append('Search unsuccessful: ' + str(exc))
            return
        count = 0
        for p in places:
            if not isinstance(p, dict):
                continue
            pid = p.get('id')
            name = (p.get('displayName') or {}).get('text', '')
            if not pid or not name or p.get('businessStatus') != 'OPERATIONAL':
                continue
            types = p.get('types') or []
            # For repairs require directory car_repair category; for towing
            # require a towing category or explicitly named tow/roadside service.
            if kind == 'repair' and 'car_repair' not in types:
                continue
            if kind == 'transport' and not ('towing_service' in types or any(t in name.lower() for t in ('tow', 'roadside', 'wrecker'))):
                continue
            rating = p.get('rating')
            if not isinstance(rating, (int, float)) or not math.isfinite(rating) or not 1 <= rating <= 5:
                rating = None
            reviews = p.get('userRatingCount', 0)
            if not isinstance(reviews, int) or reviews < 0:
                reviews = 0
            candidate = dict(id=pid, kind=kind, name=name,
                             address=p.get('formattedAddress', 'Address not supplied'),
                             rating=rating, reviews=reviews,
                             phone=p.get('nationalPhoneNumber'),
                             website=safe_url(p.get('websiteUri')),
                             maps=safe_url(p.get('googleMapsUri')),
                             matched_primary=primary)
            key = (kind, pid)
            if key in self.candidates:
                candidate['matched_primary'] |= self.candidates[key]['matched_primary']
            self.candidates[key] = candidate
            count += 1
        self.trace.append(f'Accepted {count} directory listings after category and operating-status filters.')

    def run(self):
        if not self.location:
            raise ValueError('City or ZIP is required for live search.')
        kinds = ['repair']
        if 'towing' in self.plan['transport'].lower():
            kinds.insert(0, 'transport')
        for kind in kinds:
            for i, query in enumerate(self.queries(kind)):
                if len(self.rank(kind)) >= 3 and any(c['phone'] or c['website'] for c in self.rank(kind)):
                    break
                if (kind, query) not in self.attempted:
                    self._collect(kind, query, i == 0)
        self.status = 'review' if any(self.rank(k) for k in kinds) else 'unresolved'
        self.trace.append('Ranked available directory results; actual capability, travel distance, hours and appointments remain unverified.')
        return {k: self.rank(k) for k in kinds}

    def reject(self, kind, pid):
        self.excluded.add((kind, pid))
        self.trace.append('An option was rejected; selecting alternatives and broadening search if needed.')
        return self.run()
