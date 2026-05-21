"""
FindChips API integration service for MPN validation.
"""
import json
import asyncio
from pathlib import Path
from typing import Optional, Dict, List
import aiohttp
from functools import lru_cache


def _parse_stock_value(stock_value: str) -> int:
    try:
        if stock_value is None:
            return 0
        cleaned = str(stock_value).replace(",", "").strip()
        return int(cleaned) if cleaned else 0
    except (ValueError, TypeError):
        return 0


class FindChipsValidator:
    """Service to validate MPNs against FindChips API and allowed suppliers."""
    
    API_BASE_URL_WITH_ALTERNATES = "https://internal.supremecomponents.com/automate/findchips/findchips-single.php"
    API_BASE_URL_FASTER = "https://internal.supremecomponents.com/automate/findchips/fc-quick.php"
    
    NEED_ALTERNATES = False  # Toggle this to switch between API endpoints
    API_BASE_URL = API_BASE_URL_WITH_ALTERNATES if NEED_ALTERNATES else API_BASE_URL_FASTER
    MAX_CONCURRENT_LOOKUPS = 8
    
    def __init__(self):
        self._allowed_suppliers = self._load_allowed_suppliers()
        self._session: Optional[aiohttp.ClientSession] = None
        self._lookup_semaphore = asyncio.Semaphore(self.MAX_CONCURRENT_LOOKUPS)
    
    def _load_allowed_suppliers(self) -> set:
        """Load allowed supplier names from cf_allowed_apis.json."""
        json_path = Path(__file__).parent / "cf_allowed_apis.json"
        
        try:
            with open(json_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Extract supplier names where source is "Findchips" and enable is True
            suppliers = {
                " ".join(item['supplier'].split()).lower()
                for item in data
                if item.get('enable') and item.get('source') == 'Findchips'
            }
            
            print(f"✓ Loaded {len(suppliers)} allowed FindChips suppliers")
            return suppliers
            
        except Exception as e:
            print(f"✗ Error loading allowed suppliers: {e}")
            return set()
    
    async def _get_session(self) -> aiohttp.ClientSession:
        """Get or create aiohttp session."""
        if self._session is None or self._session.closed:
            timeout = aiohttp.ClientTimeout(total=30)
            # Disable SSL verification for internal API
            connector = aiohttp.TCPConnector(ssl=False, limit=50)
            self._session = aiohttp.ClientSession(timeout=timeout, connector=connector)
        return self._session
    
    async def close(self):
        """Close the aiohttp session."""
        if self._session and not self._session.closed:
            await self._session.close()
    
    async def validate_mpn(self, mpn: str) -> Dict:
        """
        Validate an MPN against FindChips API.
        
        Args:
            mpn: Manufacturer Part Number to validate
            
        Returns:
            Dict with validation result:
            {
                'valid': bool,
                'buy_link': str or None,
                'supplier_name': str or None,
                'stock': str or None,
                'error': str or None
            }
        """
        if not mpn or not mpn.strip():
            return {
                'valid': False,
                'buy_link': None,
                'supplier_name': None,
                'stock': None,
                'total_ats': 0,
                'supplier_stocks': [],
                'error': 'Empty MPN'
            }
        
        try:
            session = await self._get_session()
            url = f"{self.API_BASE_URL}?keyword={mpn.strip()}"

            async with self._lookup_semaphore:
                async with session.get(url) as response:
                    if response.status != 200:
                        return {
                            'valid': False,
                            'buy_link': None,
                            'supplier_name': None,
                            'stock': None,
                            'total_ats': 0,
                            'supplier_stocks': [],
                            'error': f'API returned status {response.status}'
                        }

                    data = await response.json()
                
                # Check if API call was successful
                if not data.get('Success'):
                    return {
                        'valid': False,
                        'buy_link': None,
                        'supplier_name': None,
                        'stock': None,
                        'total_ats': 0,
                        'supplier_stocks': [],
                        'error': 'API returned unsuccessful response'
                    }
                
                # Look for suppliers in the allowed list
                suppliers_data = data.get('data', [])
                
                source_url = data.get('source_url')
                supplier_stocks = []
                total_ats = 0
                first_supplier_with_stock = None
                allowed_suppliers_found = 0

                for supplier_obj in suppliers_data:
                    supplier_display = " ".join(supplier_obj.get('supplierName', '').split())
                    supplier_name = supplier_display.lower()
                    
                    # Check if this supplier is in our allowed list
                    if supplier_name in self._allowed_suppliers:
                        allowed_suppliers_found += 1
                        supplier_results = supplier_obj.get('supplierResults', [])
                        supplier_stock_total = 0

                        for result in supplier_results:
                            stock = _parse_stock_value(result.get('stock', '0'))
                            supplier_stock_total += stock

                        if supplier_stock_total > 0:
                            supplier_stocks.append({
                                'supplier': supplier_display,
                                'stock': supplier_stock_total
                            })
                            total_ats += supplier_stock_total
                            if first_supplier_with_stock is None:
                                first_supplier_with_stock = supplier_display

                if supplier_stocks:
                    buy_link = source_url or None

                    return {
                        'valid': True,
                        'buy_link': buy_link,
                        'supplier_name': first_supplier_with_stock,
                        'stock': str(total_ats),
                        'total_ats': total_ats,
                        'supplier_stocks': supplier_stocks,
                        'error': None
                    }

                if allowed_suppliers_found > 0:
                    return {
                        'valid': True,
                        'buy_link': source_url or None,
                        'supplier_name': None,
                        'stock': '0',
                        'total_ats': 0,
                        'supplier_stocks': [],
                        'error': 'No stock'
                    }
                
                # No valid supplier found
                return {
                    'valid': False,
                    'buy_link': None,
                    'supplier_name': None,
                    'stock': None,
                    'total_ats': 0,
                    'supplier_stocks': [],
                    'error': 'No allowed suppliers found with stock'
                }
                
        except asyncio.TimeoutError:
            return {
                'valid': False,
                'buy_link': None,
                'supplier_name': None,
                'stock': None,
                'total_ats': 0,
                'supplier_stocks': [],
                'error': 'Request timeout'
            }
        except Exception as e:
            return {
                'valid': False,
                'buy_link': None,
                'supplier_name': None,
                'stock': None,
                'total_ats': 0,
                'supplier_stocks': [],
                'error': str(e)
            }
    
    async def validate_multiple_mpns(self, mpns: List[str]) -> Dict[str, Dict]:
        """
        Validate multiple MPNs against FindChips using bounded async concurrency.
        """
        validation_map: Dict[str, Dict] = {}
        if not mpns:
            return validation_map

        unique_mpns: List[str] = []
        seen = set()
        for mpn in mpns:
            if mpn in seen:
                continue
            seen.add(mpn)
            unique_mpns.append(mpn)

        tasks = [self.validate_mpn(mpn) for mpn in unique_mpns]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        for mpn, result in zip(unique_mpns, results):
            if isinstance(result, Exception):
                validation_map[mpn] = {
                    'valid': False,
                    'buy_link': None,
                    'supplier_name': None,
                    'stock': None,
                    'total_ats': 0,
                    'supplier_stocks': [],
                    'error': str(result)
                }
            else:
                validation_map[mpn] = result

        return validation_map


# Singleton instance
_validator_instance: Optional[FindChipsValidator] = None


def get_validator() -> FindChipsValidator:
    """Get or create singleton validator instance."""
    global _validator_instance
    if _validator_instance is None:
        _validator_instance = FindChipsValidator()
    return _validator_instance
