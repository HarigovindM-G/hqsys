"""
Zerodha Broker Integration
Handles authentication and API communication with Zerodha
"""

from kiteconnect import KiteConnect
import requests
import pyotp
import logging
from urllib.parse import urlparse, parse_qs
from datetime import datetime
import re

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ZerodhaBroker:
    """
    Zerodha broker connection and order management
    """
    
    def __init__(self):
        """Initialize Zerodha broker"""
        self.kite = None
        self.access_token = None
        self.user_id = None
        self.api_key = None
        self.api_secret = None
        
    def login(self, user_id, password, totp_key, api_key, api_secret):
        """
        Login to Zerodha using credentials and TOTP
        
        Args:
            user_id: Zerodha user ID (e.g., 'VXX550')
            password: Zerodha password
            totp_key: TOTP secret key for 2FA
            api_key: Zerodha API key
            api_secret: Zerodha API secret
            
        Returns:
            dict: Login status and details
        """
        try:
            self.user_id = user_id
            self.api_key = api_key
            self.api_secret = api_secret
            
            logger.info("Starting Zerodha login process...")
            
            # Create session
            session = requests.Session()
            session.headers.update({
                'Accept': 'application/json',
                'Accept-Encoding': 'identity'
            })
            
            # Step 1: Get login URL
            base_url = f'https://kite.trade/connect/login?v=3&api_key={api_key}'
            login_url = session.get(base_url).url
            logger.info(f"Login URL obtained: {login_url}")
            
            # Step 2: Submit credentials
            login_data = {
                'user_id': user_id,
                'password': password
            }
            
            logger.info("Submitting login credentials...")
            login_resp = session.post('https://kite.zerodha.com/api/login', data=login_data)
            login_result = login_resp.json()
            
            if login_resp.status_code != 200 or 'data' not in login_result:
                error_msg = login_result.get('message', 'Unknown error')
                logger.error(f"Login failed: {error_msg}")
                return {
                    'success': False,
                    'message': f"Login failed: {error_msg}"
                }
            
            logger.info("✓ Credentials accepted, proceeding with 2FA...")
            
            # Step 3: Submit TOTP (2FA)
            totp = pyotp.TOTP(totp_key)
            twofa_data = {
                'user_id': user_id,
                'request_id': login_result['data']['request_id'],
                'twofa_value': totp.now()
            }
            
            logger.info("Submitting TOTP for 2FA...")
            twofa_resp = session.post('https://kite.zerodha.com/api/twofa', data=twofa_data)
            twofa_result = twofa_resp.json()
            
            if twofa_resp.status_code != 200:
                error_msg = twofa_result.get('message', 'Unknown error')
                logger.error(f"2FA failed: {error_msg}")
                return {
                    'success': False,
                    'message': f"2FA failed: {error_msg}"
                }
            
            logger.info("✓ 2FA successful, obtaining request token...")
            
            # Step 4: Get request token from redirect
            auth_url = f"{login_url}&skip_session=true"
            
            try:
                final_redirect = session.get(auth_url, allow_redirects=True)
                request_token = parse_qs(urlparse(final_redirect.url).query)['request_token'][0]
            except Exception as e:
                # Try to extract from error message
                request_token = self._extract_request_token_from_error(str(e))
                if not request_token:
                    logger.error("Could not extract request token")
                    return {
                        'success': False,
                        'message': 'Could not extract request token from redirect'
                    }
            
            logger.info(f"✓ Request token obtained: {request_token[:10]}...")
            
            # Step 5: Generate session with access token
            logger.info("Generating session...")
            self.kite = KiteConnect(api_key=api_key)
            data = self.kite.generate_session(request_token, api_secret=api_secret)
            self.access_token = data["access_token"]
            self.kite.set_access_token(self.access_token)
            
            logger.info("✓ Session generated successfully!")
            
            # Step 6: Verify login by fetching profile
            logger.info("Verifying login...")
            profile = self.kite.profile()
            
            logger.info(f"✓ Login successful! User: {profile['user_name']} ({profile['email']})")
            
            return {
                'success': True,
                'message': 'Login successful',
                'data': {
                    'user_id': user_id,
                    'user_name': profile['user_name'],
                    'email': profile['email'],
                    'access_token': self.access_token,
                    'login_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                }
            }
            
        except Exception as e:
            logger.error(f"Login error: {str(e)}")
            return {
                'success': False,
                'message': f"Login error: {str(e)}"
            }
    
    def _extract_request_token_from_error(self, error_message):
        """Extract request token from error message if redirect failed"""
        match = re.search(r'url: ([^ ]+)', str(error_message))
        if match:
            url = match.group(1)
            query_params = parse_qs(urlparse(url).query)
            if 'request_token' in query_params:
                return query_params['request_token'][0]
        return None
    
    def is_logged_in(self):
        """Check if currently logged in"""
        return self.kite is not None and self.access_token is not None
    
    def get_profile(self):
        """
        Get user profile
        
        Returns:
            dict: User profile data
        """
        try:
            if not self.is_logged_in():
                return {'success': False, 'message': 'Not logged in'}
            
            profile = self.kite.profile()
            return {'success': True, 'data': profile}
            
        except Exception as e:
            logger.error(f"Error fetching profile: {str(e)}")
            return {'success': False, 'message': str(e)}
    
    def get_holdings(self):
        """
        Get current holdings
        
        Returns:
            dict: Holdings data
        """
        try:
            if not self.is_logged_in():
                return {'success': False, 'message': 'Not logged in'}
            
            holdings = self.kite.holdings()
            return {'success': True, 'data': holdings}
            
        except Exception as e:
            logger.error(f"Error fetching holdings: {str(e)}")
            return {'success': False, 'message': str(e)}
    
    def get_positions(self):
        """
        Get current positions
        
        Returns:
            dict: Positions data
        """
        try:
            if not self.is_logged_in():
                return {'success': False, 'message': 'Not logged in'}
            
            positions = self.kite.positions()
            return {'success': True, 'data': positions}
            
        except Exception as e:
            logger.error(f"Error fetching positions: {str(e)}")
            return {'success': False, 'message': str(e)}
    
    def get_margins(self):
        """
        Get account margins
        
        Returns:
            dict: Margins data
        """
        try:
            if not self.is_logged_in():
                return {'success': False, 'message': 'Not logged in'}
            
            margins = self.kite.margins()
            return {'success': True, 'data': margins}
            
        except Exception as e:
            logger.error(f"Error fetching margins: {str(e)}")
            return {'success': False, 'message': str(e)}
        
    def place_market_order(self, symbol, transaction_type, quantity, 
                          exchange="NSE", product="CNC", variety="regular"):
        """
        Place a market order
        
        Args:
            symbol: Trading symbol (e.g., 'RELIANCE', 'TCS')
            transaction_type: 'BUY' or 'SELL'
            quantity: Number of shares
            exchange: 'NSE' or 'BSE' (default: NSE)
            product: 'CNC' (delivery), 'MIS' (intraday), 'NRML' (default: CNC)
            variety: 'regular', 'amo' (default: regular)
            
        Returns:
            dict: Order response with order_id
        """
        try:
            if not self.is_logged_in():
                return {'success': False, 'message': 'Not logged in'}
            
            logger.info(f"Placing MARKET order: {transaction_type} {quantity} {symbol}")
            
            order_id = self.kite.place_order(
                variety=variety,
                exchange=exchange,
                tradingsymbol=symbol,
                transaction_type=transaction_type,
                quantity=int(quantity),
                product=product,
                order_type="MARKET",
                validity="DAY"
            )
            
            logger.info(f"✓ Market order placed successfully. Order ID: {order_id}")
            
            return {
                'success': True,
                'message': 'Market order placed successfully',
                'data': {'order_id': order_id}
            }
            
        except Exception as e:
            logger.error(f"Error placing market order: {str(e)}")
            return {'success': False, 'message': str(e)}
    
    def place_limit_order(self, symbol, transaction_type, quantity, price,
                         exchange="NSE", product="CNC", variety="regular"):
        """
        Place a limit order
        
        Args:
            symbol: Trading symbol (e.g., 'RELIANCE', 'TCS')
            transaction_type: 'BUY' or 'SELL'
            quantity: Number of shares
            price: Limit price
            exchange: 'NSE' or 'BSE' (default: NSE)
            product: 'CNC' (delivery), 'MIS' (intraday), 'NRML' (default: CNC)
            variety: 'regular', 'amo' (default: regular)
            
        Returns:
            dict: Order response with order_id
        """
        try:
            if not self.is_logged_in():
                return {'success': False, 'message': 'Not logged in'}
            
            logger.info(f"Placing LIMIT order: {transaction_type} {quantity} {symbol} @ ₹{price}")
            
            order_id = self.kite.place_order(
                variety=variety,
                exchange=exchange,
                tradingsymbol=symbol,
                transaction_type=transaction_type,
                quantity=int(quantity),
                product=product,
                order_type="LIMIT",
                price=float(price),
                validity="DAY"
            )
            
            logger.info(f"✓ Limit order placed successfully. Order ID: {order_id}")
            
            return {
                'success': True,
                'message': 'Limit order placed successfully',
                'data': {'order_id': order_id}
            }
            
        except Exception as e:
            logger.error(f"Error placing limit order: {str(e)}")
            return {'success': False, 'message': str(e)}
    
    def get_orders(self):
        """
        Get all orders for the day
        
        Returns:
            dict: List of orders
        """
        try:
            if not self.is_logged_in():
                return {'success': False, 'message': 'Not logged in'}
            
            orders = self.kite.orders()
            return {'success': True, 'data': orders}
            
        except Exception as e:
            logger.error(f"Error fetching orders: {str(e)}")
            return {'success': False, 'message': str(e)}
    
    def get_order_history(self, order_id):
        """
        Get order history/details
        
        Args:
            order_id: Order ID to fetch
            
        Returns:
            dict: Order history
        """
        try:
            if not self.is_logged_in():
                return {'success': False, 'message': 'Not logged in'}
            
            history = self.kite.order_history(order_id)
            return {'success': True, 'data': history}
            
        except Exception as e:
            logger.error(f"Error fetching order history: {str(e)}")
            return {'success': False, 'message': str(e)}
    
    def cancel_order(self, order_id, variety="regular"):
        """
        Cancel an order
        
        Args:
            order_id: Order ID to cancel
            variety: Order variety (default: regular)
            
        Returns:
            dict: Cancellation response
        """
        try:
            if not self.is_logged_in():
                return {'success': False, 'message': 'Not logged in'}
            
            logger.info(f"Cancelling order: {order_id}")
            
            result = self.kite.cancel_order(
                variety=variety,
                order_id=order_id
            )
            
            logger.info(f"✓ Order cancelled successfully")
            
            return {
                'success': True,
                'message': 'Order cancelled successfully',
                'data': {'order_id': result}
            }
            
        except Exception as e:
            logger.error(f"Error cancelling order: {str(e)}")
            return {'success': False, 'message': str(e)}
    
    def modify_order(self, order_id, quantity=None, price=None, order_type=None, variety="regular"):
        """
        Modify an existing order
        
        Args:
            order_id: Order ID to modify
            quantity: New quantity (optional)
            price: New price (optional)
            order_type: New order type (optional)
            variety: Order variety (default: regular)
            
        Returns:
            dict: Modification response
        """
        try:
            if not self.is_logged_in():
                return {'success': False, 'message': 'Not logged in'}
            
            logger.info(f"Modifying order: {order_id}")
            
            result = self.kite.modify_order(
                variety=variety,
                order_id=order_id,
                quantity=int(quantity) if quantity else None,
                price=float(price) if price else None,
                order_type=order_type
            )
            
            logger.info(f"✓ Order modified successfully")
            
            return {
                'success': True,
                'message': 'Order modified successfully',
                'data': {'order_id': result}
            }
            
        except Exception as e:
            logger.error(f"Error modifying order: {str(e)}")
            return {'success': False, 'message': str(e)}
    
    def get_quote(self, symbols, exchange="NSE"):
        """
        Get current price quote for symbols
        
        Args:
            symbols: Single symbol or list of symbols (e.g., 'RELIANCE' or ['RELIANCE', 'TCS'])
            exchange: Exchange (default: NSE)
            
        Returns:
            dict: Quote data
        """
        try:
            if not self.is_logged_in():
                return {'success': False, 'message': 'Not logged in'}
            
            # Convert to list if single symbol
            if isinstance(symbols, str):
                symbols = [symbols]
            
            # Format symbols with exchange prefix
            formatted_symbols = [f"{exchange}:{symbol}" for symbol in symbols]
            
            quotes = self.kite.quote(formatted_symbols)
            return {'success': True, 'data': quotes}
            
        except Exception as e:
            logger.error(f"Error fetching quote: {str(e)}")
            return {'success': False, 'message': str(e)}
    
    def get_ltp(self, symbols, exchange="NSE"):
        """
        Get last traded price (LTP) for symbols
        
        Args:
            symbols: Single symbol or list of symbols
            exchange: Exchange (default: NSE)
            
        Returns:
            dict: LTP data
        """
        try:
            if not self.is_logged_in():
                return {'success': False, 'message': 'Not logged in'}
            
            # Convert to list if single symbol
            if isinstance(symbols, str):
                symbols = [symbols]
            
            # Format symbols with exchange prefix
            formatted_symbols = [f"{exchange}:{symbol}" for symbol in symbols]
            
            ltp = self.kite.ltp(formatted_symbols)
            return {'success': True, 'data': ltp}
            
        except Exception as e:
            logger.error(f"Error fetching LTP: {str(e)}")
            return {'success': False, 'message': str(e)}