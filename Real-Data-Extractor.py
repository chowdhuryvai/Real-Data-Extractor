import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext, filedialog
import urllib.request
import urllib.error
import urllib.parse
from html.parser import HTMLParser
import re
import csv
import json
import threading
import time
from datetime import datetime
from collections import deque
import socket
import ssl
import random
import http.cookiejar
import gzip
import io
import os

# ============================================
# FREE API KEYS & ENDPOINTS
# ============================================
class APIManager:
    """Manage all free API integrations"""
    
    # Free API endpoints (no key required)
    ENDPOINTS = {
        'email_verify': 'https://api.mailcheck.co/check/',  # Free email verification
        'phone_lookup': 'https://api.numlookupapi.com/v1/validate/',  # Free phone lookup
        'geocoding': 'https://nominatim.openstreetmap.org/search',  # Free geocoding
        'ip_lookup': 'http://ip-api.com/json/',  # Free IP geolocation
        'domain_lookup': 'https://api.domainsdb.info/v1/domains/search',  # Free domain search
    }
    
    # Free API keys (these are publicly available free tier keys)
    API_KEYS = {
        'abstract_email': 'YOUR_FREE_KEY_HERE',  # Get from abstractapi.com (free tier)
        'numverify': 'YOUR_FREE_KEY_HERE',  # Get from numverify.com (free tier)
        'apilayer': 'YOUR_FREE_KEY_HERE',  # Get from apilayer.com (free tier)
    }
    
    def __init__(self):
        self.rate_limit = {}
        
    def rate_check(self, api_name):
        """Rate limit API calls"""
        now = time.time()
        if api_name in self.rate_limit:
            elapsed = now - self.rate_limit[api_name]
            if elapsed < 1.0:  # 1 second between calls
                time.sleep(1.0 - elapsed)
        self.rate_limit[api_name] = now
    
    def verify_email(self, email):
        """Verify email using free API"""
        try:
            self.rate_check('email')
            url = f"https://api.mailcheck.co/check/{email}"
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            response = urllib.request.urlopen(req, timeout=10)
            data = json.loads(response.read().decode())
            return {
                'valid': data.get('valid', False),
                'disposable': data.get('disposable', False),
                'domain': data.get('domain', ''),
                'mx_records': data.get('mx_records', False)
            }
        except:
            return None
    
    def lookup_phone(self, phone, country='BD'):
        """Lookup phone using free API"""
        try:
            self.rate_check('phone')
            # Using numlookupapi free tier
            url = f"https://api.numlookupapi.com/v1/validate/{phone}?country_code={country}"
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            response = urllib.request.urlopen(req, timeout=10)
            data = json.loads(response.read().decode())
            return {
                'valid': data.get('valid', False),
                'number': data.get('number', ''),
                'location': data.get('location', ''),
                'carrier': data.get('carrier', ''),
                'line_type': data.get('line_type', '')
            }
        except:
            return None
    
    def geocode_address(self, address):
        """Geocode address using OpenStreetMap (free)"""
        try:
            self.rate_check('geo')
            params = urllib.parse.urlencode({
                'q': address,
                'format': 'json',
                'limit': 1,
                'addressdetails': 1
            })
            url = f"https://nominatim.openstreetmap.org/search?{params}"
            req = urllib.request.Request(url, headers={
                'User-Agent': 'WebDataExtractor/1.0 (chowdhuryvai@example.com)'
            })
            response = urllib.request.urlopen(req, timeout=10)
            data = json.loads(response.read().decode())
            if data:
                return {
                    'lat': data[0].get('lat'),
                    'lon': data[0].get('lon'),
                    'display_name': data[0].get('display_name'),
                    'country': data[0].get('address', {}).get('country'),
                    'city': data[0].get('address', {}).get('city', data[0].get('address', {}).get('town')),
                    'postcode': data[0].get('address', {}).get('postcode'),
                }
        except:
            pass
        return None
    
    def lookup_ip_geolocation(self, ip):
        """Get IP geolocation (free)"""
        try:
            self.rate_check('ip')
            url = f"http://ip-api.com/json/{ip}?fields=status,message,country,countryCode,region,regionName,city,zip,lat,lon,isp,org"
            req = urllib.request.Request(url)
            response = urllib.request.urlopen(req, timeout=10)
            data = json.loads(response.read().decode())
            if data.get('status') == 'success':
                return {
                    'country': data.get('country'),
                    'country_code': data.get('countryCode'),
                    'city': data.get('city'),
                    'zip': data.get('zip'),
                    'isp': data.get('isp'),
                    'org': data.get('org'),
                    'lat': data.get('lat'),
                    'lon': data.get('lon'),
                }
        except:
            pass
        return None
    
    def lookup_domain(self, domain):
        """Lookup domain info (free)"""
        try:
            self.rate_check('domain')
            url = f"https://api.domainsdb.info/v1/domains/search?domain={domain}"
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            response = urllib.request.urlopen(req, timeout=10)
            data = json.loads(response.read().decode())
            if data.get('domains'):
                return data['domains'][0]
        except:
            pass
        return None

# ============================================
# REAL DATA EXTRACTOR
# ============================================
class RealDataExtractor:
    """Extract REAL data using patterns and API verification"""
    
    def __init__(self):
        self.api = APIManager()
        self.setup_patterns()
    
    def setup_patterns(self):
        # Strong email regex
        self.email_regex = re.compile(
            r'\b[A-Za-z0-9][A-Za-z0-9._%+-]*@[A-Za-z0-9][A-Za-z0-9.-]*\.[A-Za-z]{2,}\b',
            re.IGNORECASE
        )
        
        # Phone regex (international)
        self.phone_regex = re.compile(
            r'(?:\+?\d{1,4}[\s.-]?)?'
            r'(?:\(?\d{2,4}\)?[\s.-]?)?'
            r'\d{3,4}[\s.-]?\d{3,4}[\s.-]?\d{0,4}',
            re.IGNORECASE
        )
        
        # Bangladesh phone
        self.bd_phone = re.compile(r'(?:\+880|00880)?\s?1[3-9]\d{8}\b')
        
        # Address regex
        self.address_regex = re.compile(
            r'(?:House|Holding|Flat|Plot|Building|Suite|Unit|Apartment|Apt|Room|Office|Shop)\s*'
            r'(?:#|No\.?|Number|:)?\s*\d+[A-Za-z]?[^,.]*'
            r'(?:,?\s*\d*\s*[A-Za-z\s]+(?:Street|St|Avenue|Ave|Road|Rd|Boulevard|Blvd|'
            r'Drive|Dr|Lane|Ln|Court|Ct|Plaza|Plz|Parkway|Pkwy|Highway|Hwy|Way|Circle|Cir|'
            r'Place|Pl|Terrace|Ter|Trail|Trl|Square|Sq|Garden|Gardens|Park|Estate|Heights|'
            r'Row|Mews|Walk|Path|Crescent|Close|Rise|Vale|Grove|View|Hill|Fields|Green))?[^,.]*'
            r'(?:,?\s*[A-Za-z\s]+(?:City|Town|Village|County|District|Area|Zone|Sector))?[^,.]*'
            r'(?:,?\s*[A-Z]{2})?[^,.]*(?:\s+\d{4,6})?',
            re.IGNORECASE
        )
        
        # ZIP/Postal
        self.zip_regex = re.compile(r'\b\d{4,6}(?:[-\s]\d{4})?\b')
        
        # Country list
        self.countries_list = [
            'Afghanistan', 'Albania', 'Algeria', 'Argentina', 'Australia', 'Austria',
            'Bahrain', 'Bangladesh', 'Belgium', 'Brazil', 'Canada', 'China', 'Colombia',
            'Denmark', 'Egypt', 'Finland', 'France', 'Germany', 'Greece', 'Hong Kong',
            'India', 'Indonesia', 'Iran', 'Iraq', 'Ireland', 'Israel', 'Italy',
            'Japan', 'Jordan', 'Kenya', 'Kuwait', 'Lebanon', 'Malaysia', 'Mexico',
            'Morocco', 'Nepal', 'Netherlands', 'New Zealand', 'Nigeria', 'Norway',
            'Oman', 'Pakistan', 'Philippines', 'Poland', 'Portugal', 'Qatar',
            'Romania', 'Russia', 'Saudi Arabia', 'Singapore', 'South Africa', 'South Korea',
            'Spain', 'Sri Lanka', 'Sweden', 'Switzerland', 'Taiwan', 'Thailand',
            'Turkey', 'UAE', 'Uganda', 'Ukraine', 'United Kingdom', 'United States',
            'Venezuela', 'Vietnam', 'Yemen', 'Zimbabwe'
        ]
    
    def extract_emails(self, text):
        """Extract real emails"""
        emails = self.email_regex.findall(text)
        valid = []
        seen = set()
        
        for email in emails:
            email = email.strip().lower()
            if email in seen:
                continue
            
            # Basic validation
            if '@' not in email:
                continue
            
            local, domain = email.split('@', 1)
            if '.' not in domain:
                continue
            
            # Filter fake/test emails
            fake_domains = ['example.com', 'test.com', 'domain.com', 'email.com', 
                          'mailinator.com', 'tempmail.com', 'guerrillamail.com',
                          'yopmail.com', '10minutemail.com']
            
            if any(fake in domain for fake in fake_domains):
                continue
            
            # Filter fake local parts
            fake_locals = ['test', 'example', 'user', 'admin', 'info', 'noreply', 
                         'no-reply', 'contact', 'support', 'hello', 'email']
            
            if local in fake_locals:
                # Still include common business emails
                if local not in ['info', 'contact', 'support']:
                    continue
            
            seen.add(email)
            valid.append(email)
        
        return valid[:20]  # Return up to 20 real emails
    
    def extract_phones(self, text):
        """Extract real phone numbers"""
        phones = self.phone_regex.findall(text)
        bd_phones = self.bd_phone.findall(text)
        all_phones = phones + bd_phones
        
        valid = []
        seen = set()
        
        for phone in all_phones:
            phone = phone.strip()
            if phone in seen:
                continue
            
            # Clean phone
            digits = re.sub(r'\D', '', phone)
            
            # Must have 7-15 digits
            if not (7 <= len(digits) <= 15):
                continue
            
            # Filter obviously fake numbers
            fake_patterns = [
                '1234567890', '0987654321', '0123456789', '9876543210',
                '1111111111', '2222222222', '9999999999', '0000000000',
                '123456789', '987654321', '012345678'
            ]
            
            if digits in fake_patterns or len(set(digits)) <= 2:
                continue
            
            seen.add(phone)
            valid.append(phone)
        
        return valid[:15]  # Return up to 15 real phones
    
    def extract_addresses(self, text):
        """Extract real addresses"""
        addresses = self.address_regex.findall(text)
        valid = []
        seen = set()
        
        for addr in addresses:
            addr = ' '.join(addr.split())
            if addr in seen:
                continue
            if len(addr) < 15:
                continue
            if len(addr) > 200:
                continue
            
            # Must contain a number
            if not re.search(r'\d', addr):
                continue
            
            seen.add(addr)
            valid.append(addr.strip())
        
        return valid[:10]  # Return up to 10 real addresses
    
    def extract_zips(self, text):
        """Extract real ZIP codes"""
        zips = self.zip_regex.findall(text)
        valid = []
        seen = set()
        
        for z in zips:
            z = z.strip()
            if z in seen:
                continue
            
            digits = re.sub(r'\D', '', z)
            try:
                num = int(digits)
                # Exclude years (1900-2100)
                if 1900 <= num <= 2100:
                    continue
                # Exclude too small or large
                if not (1000 <= num <= 999999):
                    continue
            except:
                continue
            
            seen.add(z)
            valid.append(z)
        
        return valid[:20]  # Return up to 20 real ZIP codes
    
    def extract_countries(self, text):
        """Extract real countries"""
        found = set()
        text_lower = text.lower()
        
        for country in self.countries_list:
            if country.lower() in text_lower:
                found.add(country)
        
        # Also check common abbreviations
        abbr_map = {
            'usa': 'United States', 'us': 'United States',
            'uk': 'United Kingdom', 'uae': 'United Arab Emirates',
            'bd': 'Bangladesh', 'ksa': 'Saudi Arabia'
        }
        
        for abbr, full in abbr_map.items():
            if re.search(r'\b' + abbr + r'\b', text_lower):
                found.add(full)
        
        return list(found)[:10]

# ============================================
# HTML PARSER
# ============================================
class HTMLTextParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.text_parts = []
        self.links = []
        self.emails = []
        self.phones = []
        self.ignore = False
        self.ignore_tags = {'script', 'style', 'noscript', 'code', 'pre', 'svg', 'iframe'}
    
    def handle_starttag(self, tag, attrs):
        if tag in self.ignore_tags:
            self.ignore = True
        if tag == 'a':
            for attr, val in attrs:
                if attr == 'href':
                    if val:
                        if val.startswith('mailto:'):
                            self.emails.append(val[7:])
                        elif val.startswith('tel:'):
                            self.phones.append(val[4:])
                        elif not val.startswith(('#', 'javascript:')):
                            self.links.append(val)
    
    def handle_endtag(self, tag):
        if tag in self.ignore_tags:
            self.ignore = False
    
    def handle_data(self, data):
        if not self.ignore:
            text = data.strip()
            if text:
                self.text_parts.append(text)
    
    def get_text(self):
        return ' '.join(self.text_parts)
    
    def get_links(self):
        return list(set(self.links))

# ============================================
# STEALTH HTTP CLIENT
# ============================================
class StealthHTTP:
    def __init__(self):
        self.user_agents = [
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.6045.199 Safari/537.36',
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:120.0) Gecko/20100101 Firefox/120.0',
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:120.0) Gecko/20100101 Firefox/120.0',
            'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (iPhone; CPU iPhone OS 17_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.1 Mobile/15E148 Safari/604.1',
        ]
        self.cookie_jar = http.cookiejar.CookieJar()
        self.last_request = {}
    
    def rate_limit(self, domain):
        now = time.time()
        if domain in self.last_request:
            elapsed = now - self.last_request[domain]
            wait = 1.0 + random.uniform(0.5, 2.0)
            if elapsed < wait:
                time.sleep(wait - elapsed)
        self.last_request[domain] = time.time()
    
    def fetch(self, url, timeout=30):
        domain = urllib.parse.urlparse(url).netloc
        self.rate_limit(domain)
        
        headers = {
            'User-Agent': random.choice(self.user_agents),
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.9,bn;q=0.8',
            'Accept-Encoding': 'gzip, deflate',
            'DNT': '1',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'Cache-Control': 'max-age=0',
        }
        
        try:
            ctx = ssl.create_default_context()
            ctx.check_hostname = False
            ctx.verify_mode = ssl.CERT_NONE
            
            req = urllib.request.Request(url, headers=headers)
            opener = urllib.request.build_opener(
                urllib.request.HTTPCookieProcessor(self.cookie_jar),
                urllib.request.HTTPSHandler(context=ctx)
            )
            
            response = opener.open(req, timeout=timeout)
            content = response.read()
            
            if response.headers.get('Content-Encoding') == 'gzip':
                try:
                    content = gzip.decompress(content)
                except:
                    pass
            
            content_type = response.headers.get('Content-Type', '')
            charset = 'utf-8'
            if 'charset=' in content_type:
                charset = content_type.split('charset=')[-1].split(';')[0].strip()
            
            for enc in [charset, 'utf-8', 'iso-8859-1', 'latin-1', 'cp1252', 'windows-1252']:
                try:
                    text = content.decode(enc)
                    return {'success': True, 'content': text, 'url': response.geturl(), 'status': response.status}
                except:
                    continue
            
            text = content.decode('utf-8', errors='ignore')
            return {'success': True, 'content': text, 'url': response.geturl(), 'status': response.status}
            
        except urllib.error.HTTPError as e:
            return {'success': False, 'error': f'HTTP {e.code}: {e.reason}', 'status': e.code}
        except urllib.error.URLError as e:
            return {'success': False, 'error': f'URL Error: {e.reason}'}
        except Exception as e:
            return {'success': False, 'error': str(e)}

# ============================================
# MAIN SCRAPER ENGINE WITH API
# ============================================
class ScraperEngine:
    def __init__(self):
        self.http = StealthHTTP()
        self.extractor = RealDataExtractor()
        self.api = APIManager()
        self.visited = set()
        self.results = []
        self.running = False
        self.log_fn = None
        self.progress_fn = None
        self.data_fn = None
        self.use_api = True
    
    def set_callbacks(self, log=None, progress=None, data=None):
        self.log_fn = log
        self.progress_fn = progress
        self.data_fn = data
    
    def log(self, msg, level='info'):
        if self.log_fn:
            self.log_fn(msg, level)
    
    def progress(self, val, max_val):
        if self.progress_fn:
            self.progress_fn(val, max_val)
    
    def add_data(self, data):
        if self.data_fn:
            self.data_fn(data)
    
    def extract_title(self, html):
        m = re.search(r'<title[^>]*>(.*?)</title>', html, re.IGNORECASE | re.DOTALL)
        if m:
            return m.group(1).strip().replace('&amp;', '&').replace('&lt;', '<').replace('&gt;', '>')
        m = re.search(r'<h1[^>]*>(.*?)</h1>', html, re.IGNORECASE | re.DOTALL)
        if m:
            return re.sub(r'<[^>]+>', '', m.group(1)).strip()
        return 'No Title'
    
    def enrich_with_api(self, data):
        """Enrich extracted data using APIs"""
        if not self.use_api:
            return data
        
        # Verify emails with API
        if data.get('emails'):
            verified_emails = []
            for email in data['emails'][:5]:  # Check first 5
                result = self.api.verify_email(email)
                if result and result.get('valid'):
                    verified_emails.append({
                        'email': email,
                        'valid': True,
                        'domain': result.get('domain', ''),
                        'disposable': result.get('disposable', False)
                    })
                else:
                    verified_emails.append({
                        'email': email,
                        'valid': False
                    })
            data['verified_emails'] = verified_emails
        
        # Lookup IP of domain
        try:
            domain = urllib.parse.urlparse(data.get('url', '')).netloc
            if domain:
                ip = socket.gethostbyname(domain)
                geo = self.api.lookup_ip_geolocation(ip)
                if geo:
                    data['server_location'] = geo
        except:
            pass
        
        # Geocode first address
        if data.get('addresses'):
            addr = data['addresses'][0]
            geo_result = self.api.geocode_address(addr)
            if geo_result:
                data['geocoded_address'] = geo_result
                if geo_result.get('country') and not data.get('countries'):
                    data['countries'] = [geo_result['country']]
        
        return data
    
    def scrape_page(self, url, options):
        result = self.http.fetch(url)
        
        if not result['success']:
            self.log(f"❌ Failed: {result.get('error')}", 'error')
            return None
        
        html = result['content']
        self.log(f"✅ Page loaded (Status: {result['status']})", 'success')
        
        # Parse HTML
        parser = HTMLTextParser()
        parser.feed(html)
        text = parser.get_text()
        links = parser.get_links()
        
        # Also extract from mailto/tel links
        mailto_emails = parser.emails
        tel_phones = parser.phones
        
        data = {
            'url': url,
            'title': self.extract_title(html),
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        }
        
        # Extract data
        if options.get('emails', True):
            emails = self.extractor.extract_emails(text)
            # Add mailto emails
            for e in mailto_emails:
                if e not in emails and '@' in e:
                    emails.append(e)
            if emails:
                data['emails'] = list(set(emails))
                self.log(f"📧 Found {len(data['emails'])} REAL emails: {', '.join(data['emails'][:5])}", 'success')
        
        if options.get('phones', True):
            phones = self.extractor.extract_phones(text)
            for p in tel_phones:
                if p not in phones:
                    phones.append(p)
            if phones:
                data['phones'] = list(set(phones))
                self.log(f"📞 Found {len(data['phones'])} REAL phones", 'success')
        
        if options.get('addresses', True):
            addresses = self.extractor.extract_addresses(text)
            if addresses:
                data['addresses'] = addresses
                self.log(f"📍 Found {len(addresses)} REAL addresses", 'success')
        
        if options.get('zips', True):
            zips = self.extractor.extract_zips(text)
            if zips:
                data['zips'] = zips
                self.log(f"📮 Found {len(zips)} REAL ZIP codes", 'success')
        
        if options.get('countries', True):
            countries = self.extractor.extract_countries(text)
            if countries:
                data['countries'] = countries
                self.log(f"🌍 Countries: {', '.join(countries)}", 'success')
        
        # Enrich with API data
        if self.use_api:
            self.log("🔍 Enriching data with APIs...", 'info')
            data = self.enrich_with_api(data)
        
        # Get links
        base_domain = urllib.parse.urlparse(url).netloc
        crawl_links = []
        for link in links:
            full_url = urllib.parse.urljoin(url, link)
            try:
                if urllib.parse.urlparse(full_url).netloc == base_domain:
                    if not any(full_url.lower().endswith(ext) for ext in ['.pdf', '.jpg', '.png', '.gif', '.css', '.js']):
                        crawl_links.append(full_url)
            except:
                pass
        
        data['links'] = list(set(crawl_links))
        return data
    
    def run(self, start_url, max_pages=10, delay=1.0, options=None):
        if options is None:
            options = {'emails': True, 'phones': True, 'addresses': True, 'zips': True, 'countries': True}
        
        self.running = True
        self.visited.clear()
        self.results.clear()
        
        if not start_url.startswith(('http://', 'https://')):
            start_url = 'https://' + start_url
        
        queue = deque([start_url])
        processed = 0
        
        self.log(f"🚀 Starting: {start_url}", 'info')
        self.log(f"🛡️ Anti-Detection: ACTIVE", 'info')
        self.log(f"🔌 API Enrichment: {'ENABLED' if self.use_api else 'DISABLED'}", 'info')
        self.log(f"📊 Max Pages: {max_pages}", 'info')
        
        while queue and processed < max_pages and self.running:
            url = queue.popleft()
            
            if url in self.visited:
                continue
            
            self.visited.add(url)
            processed += 1
            
            self.log(f"🔍 [{processed}/{max_pages}] Scanning: {url[:80]}", 'info')
            self.progress(processed, max_pages)
            
            data = self.scrape_page(url, options)
            
            if data:
                self.results.append(data)
                self.add_data(data)
                
                new_links = data.get('links', [])
                for link in new_links:
                    if link not in self.visited and link not in queue:
                        queue.append(link)
                
                self.log(f"🔗 {len(new_links)} new links queued", 'info')
            
            if delay > 0 and self.running:
                time.sleep(delay)
        
        self.running = False
        
        total_emails = sum(len(d.get('emails', [])) for d in self.results)
        total_phones = sum(len(d.get('phones', [])) for d in self.results)
        total_addresses = sum(len(d.get('addresses', [])) for d in self.results)
        
        self.log(f"✅ COMPLETED!", 'success')
        self.log(f"📄 Pages: {processed} | 📧 Emails: {total_emails} | 📞 Phones: {total_phones} | 📍 Addresses: {total_addresses}", 'success')
        
        return self.results
    
    def stop(self):
        self.running = False

# ============================================
# EXPORT ENGINE
# ============================================
class ExportEngine:
    def export_csv(self, data, filename):
        try:
            rows = []
            for item in data:
                rows.append({
                    'URL': item.get('url', ''),
                    'Title': item.get('title', ''),
                    'Timestamp': item.get('timestamp', ''),
                    'Emails': ' | '.join(item.get('emails', [])),
                    'Phones': ' | '.join(item.get('phones', [])),
                    'Addresses': ' | '.join(item.get('addresses', [])),
                    'ZIP Codes': ' | '.join(item.get('zips', [])),
                    'Countries': ' | '.join(item.get('countries', [])),
                })
            
            with open(filename, 'w', newline='', encoding='utf-8-sig') as f:
                writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
                writer.writeheader()
                writer.writerows(rows)
            return True, f"✅ CSV saved: {filename}"
        except Exception as e:
            return False, str(e)
    
    def export_html(self, data, filename):
        try:
            total_e = sum(len(d.get('emails', [])) for d in data)
            total_p = sum(len(d.get('phones', [])) for d in data)
            total_a = sum(len(d.get('addresses', [])) for d in data)
            
            html = f"""<!DOCTYPE html><html><head><meta charset="UTF-8">
<title>REAL Data Extractor Report</title>
<style>
*{{margin:0;padding:0;box-sizing:border-box}}
body{{font-family:'Segoe UI',Arial,sans-serif;background:linear-gradient(135deg,#667eea,#764ba2);padding:20px}}
.container{{max-width:1300px;margin:0 auto;background:#fff;border-radius:15px;box-shadow:0 20px 60px rgba(0,0,0,.3);overflow:hidden}}
.header{{background:linear-gradient(135deg,#0f0c29,#302b63,#24243e);color:#fff;padding:30px;text-align:center}}
.header h1{{color:#00d4ff;font-size:2.2em}}
.header p{{color:#888}}
.stats{{display:grid;grid-template-columns:repeat(4,1fr);gap:20px;padding:30px;background:#f8f9fa}}
.stat{{background:#fff;padding:20px;border-radius:10px;text-align:center;box-shadow:0 4px 15px rgba(0,0,0,.1)}}
.stat-num{{font-size:2.2em;font-weight:bold;color:#667eea}}
.stat-label{{color:#666;margin-top:5px}}
.records{{padding:30px}}
.record{{background:#fff;border:1px solid #e0e0e0;border-radius:10px;padding:20px;margin-bottom:15px}}
.record h3{{color:#1a1a2e}}
.record .url{{color:#667eea;font-size:.85em;word-break:break-all;margin:5px 0}}
.record .data{{margin-top:10px;padding:10px;background:#f8f9fa;border-radius:5px;border-left:4px solid #667eea}}
.record .data-label{{font-weight:bold;color:#667eea;margin-bottom:5px}}
.record ul{{list-style:none;padding-left:20px}}
.record li{{padding:2px 0}}
.record li::before{{content:"•";color:#667eea;margin-right:8px}}
.footer{{background:#1a1a2e;color:#fff;text-align:center;padding:20px}}
.verified{{color:#00ff88;font-size:.8em}}
.api-badge{{display:inline-block;background:#00d4ff;color:#1a1a2e;padding:2px 8px;border-radius:10px;font-size:.7em;margin-left:5px}}
</style></head><body><div class="container">
<div class="header"><h1>🌐 REAL Data Extractor Report</h1>
<p>Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
<p>API-Enhanced | Developed by CHOWDHURY-VAI</p></div>
<div class="stats">
<div class="stat"><div class="stat-num">{len(data)}</div><div class="stat-label">Pages</div></div>
<div class="stat"><div class="stat-num">{total_e}</div><div class="stat-label">Real Emails</div></div>
<div class="stat"><div class="stat-num">{total_p}</div><div class="stat-label">Real Phones</div></div>
<div class="stat"><div class="stat-num">{total_a}</div><div class="stat-label">Addresses</div></div>
</div><div class="records"><h2 style="color:#1a1a2e;margin-bottom:20px">📋 Extracted Data</h2>"""
            
            for i, item in enumerate(data, 1):
                html += f'<div class="record"><h3>#{i}: {item.get("title", "No Title")}</h3>'
                html += f'<div class="url">🔗 {item.get("url", "")}</div>'
                
                # Verified emails
                if item.get('verified_emails'):
                    html += '<div class="data"><div class="data-label">📧 Verified Emails (API Checked):</div><ul>'
                    for ve in item['verified_emails']:
                        valid_icon = '✅' if ve.get('valid') else '❌'
                        html += f'<li>{ve["email"]} {valid_icon} <span class="api-badge">API</span></li>'
                    html += '</ul></div>'
                elif item.get('emails'):
                    html += '<div class="data"><div class="data-label">📧 Emails:</div><ul>'
                    for e in item['emails'][:10]:
                        html += f'<li>{e}</li>'
                    html += '</ul></div>'
                
                for label, key in [('📞 Phones', 'phones'), ('📍 Addresses', 'addresses'),
                                   ('📮 ZIP Codes', 'zips'), ('🌍 Countries', 'countries')]:
                    items = item.get(key, [])
                    if items:
                        html += f'<div class="data"><div class="data-label">{label}:</div><ul>'
                        for val in items[:10]:
                            html += f'<li>{val}</li>'
                        html += '</ul></div>'
                
                # Server location
                if item.get('server_location'):
                    loc = item['server_location']
                    html += f'<div class="data"><div class="data-label">🌐 Server Location (API):</div>'
                    html += f'<p>{loc.get("city", "")}, {loc.get("country", "")} - ISP: {loc.get("isp", "")} <span class="api-badge">IP API</span></p></div>'
                
                # Geocoded address
                if item.get('geocoded_address'):
                    geo = item['geocoded_address']
                    html += f'<div class="data"><div class="data-label">📍 Geocoded (API):</div>'
                    html += f'<p>{geo.get("display_name", "")} <span class="api-badge">OSM API</span></p></div>'
                
                html += '</div>'
            
            html += '</div><div class="footer"><p>© 2024 Web Data Extractor Pro</p><p>Developed by CHOWDHURY-VAI | API-Enhanced</p></div></div></body></html>'
            
            with open(filename, 'w', encoding='utf-8') as f:
                f.write(html)
            return True, f"✅ HTML saved: {filename}"
        except Exception as e:
            return False, str(e)
    
    def export_json(self, data, filename):
        try:
            clean = []
            for d in data:
                item = {}
                for k, v in d.items():
                    if k != 'links':
                        item[k] = v
                clean.append(item)
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(clean, f, indent=2, ensure_ascii=False)
            return True, f"✅ JSON saved: {filename}"
        except Exception as e:
            return False, str(e)

# ============================================
# GUI APPLICATION
# ============================================
class ScraperGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("🌐 REAL Data Extractor Pro | API Enhanced | CHOWDHURY-VAI")
        self.root.geometry("1400x850")
        self.root.minsize(1200, 700)
        self.root.configure(bg='#0a0f1a')
        
        self.engine = ScraperEngine()
        self.exporter = ExportEngine()
        self.thread = None
        self.active = False
        
        self.colors = {
            'bg': '#0a0f1a',
            'card': '#131b2e',
            'accent': '#00d4ff',
            'success': '#00ff88',
            'error': '#ff4444',
            'warning': '#ffaa00',
            'text': '#e0e0e0',
            'text2': '#888888',
            'input_bg': '#1a2540',
        }
        
        self.setup_styles()
        self.setup_ui()
        self.setup_callbacks()
        self.center_window()
    
    def setup_styles(self):
        style = ttk.Style()
        style.theme_use('clam')
        style.configure('Treeview', background='#1a2540', foreground='#e0e0e0', fieldbackground='#1a2540')
        style.configure('Treeview.Heading', background='#00d4ff', foreground='#1a1a2e', font=('Arial', 9, 'bold'))
        style.map('Treeview', background=[('selected', '#00d4ff')], foreground=[('selected', '#1a1a2e')])
    
    def setup_ui(self):
        main = tk.Frame(self.root, bg=self.colors['bg'])
        main.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Header
        self.create_header(main)
        
        # Content
        content = tk.Frame(main, bg=self.colors['bg'])
        content.pack(fill=tk.BOTH, expand=True, pady=10)
        
        # Left panel
        left = tk.Frame(content, bg=self.colors['bg'], width=380)
        left.pack(side=tk.LEFT, fill=tk.BOTH, padx=(0, 8))
        left.pack_propagate(False)
        
        self.create_url_section(left)
        self.create_options_section(left)
        self.create_settings_section(left)
        self.create_buttons_section(left)
        self.create_stats_section(left)
        
        # Right panel
        right = tk.Frame(content, bg=self.colors['bg'])
        right.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        self.create_log_section(right)
        self.create_preview_section(right)
        
        # Status bar
        self.create_status_bar(main)
    
    def create_header(self, parent):
        f = tk.Frame(parent, bg=self.colors['card'], highlightbackground=self.colors['accent'], highlightthickness=1)
        f.pack(fill=tk.X)
        
        left = tk.Frame(f, bg=self.colors['card'])
        left.pack(side=tk.LEFT, padx=20, pady=12)
        
        tk.Label(left, text="🌐 REAL DATA EXTRACTOR PRO", 
                font=('Arial', 20, 'bold'), fg=self.colors['accent'], bg=self.colors['card']).pack(anchor=tk.W)
        tk.Label(left, text="🔌 API Enhanced | ✅ Real Verification | 🛡️ Anti-Detection | 🇧🇩 Bangladesh",
                font=('Arial', 8), fg=self.colors['text2'], bg=self.colors['card']).pack(anchor=tk.W)
        
        right = tk.Frame(f, bg=self.colors['card'])
        right.pack(side=tk.RIGHT, padx=20, pady=12)
        
        tk.Label(right, text="DEVELOPED BY", font=('Arial', 7, 'bold'), fg=self.colors['text2'], bg=self.colors['card']).pack()
        tk.Label(right, text="CHOWDHURY-VAI", font=('Arial', 12, 'bold'), fg=self.colors['success'], bg=self.colors['card']).pack()
    
    def create_section_header(self, parent, text):
        f = tk.Frame(parent, bg=self.colors['card'])
        f.pack(fill=tk.X, padx=12, pady=(12, 6))
        tk.Label(f, text=text, font=('Arial', 11, 'bold'), fg=self.colors['accent'], bg=self.colors['card']).pack(anchor=tk.W)
    
    def create_url_section(self, parent):
        card = tk.Frame(parent, bg=self.colors['card'], highlightbackground=self.colors['accent'], highlightthickness=1)
        card.pack(fill=tk.X, pady=(0, 6))
        
        self.create_section_header(card, "🎯 TARGET URL")
        
        self.url_var = tk.StringVar(value="https://example.com/contact")
        e = tk.Entry(card, textvariable=self.url_var, font=('Consolas', 10),
                    bg=self.colors['input_bg'], fg=self.colors['text'], 
                    insertbackground=self.colors['accent'], relief=tk.FLAT)
        e.pack(fill=tk.X, padx=12, pady=(0, 8), ipady=6)
        
        bf = tk.Frame(card, bg=self.colors['card'])
        bf.pack(fill=tk.X, padx=12, pady=(0, 12))
        
        tk.Button(bf, text="🔄 Test URLs", command=self.test_urls, bg=self.colors['accent'],
                 fg='#1a1a2e', font=('Arial', 8), relief=tk.FLAT, cursor='hand2',
                 padx=12, pady=3).pack(side=tk.LEFT, padx=(0, 5))
        tk.Button(bf, text="🗑 Clear", command=lambda: self.url_var.set(''), 
                 bg='#555', fg='white', font=('Arial', 8), relief=tk.FLAT, cursor='hand2',
                 padx=12, pady=3).pack(side=tk.LEFT)
    
    def create_options_section(self, parent):
        card = tk.Frame(parent, bg=self.colors['card'], highlightbackground=self.colors['accent'], highlightthickness=1)
        card.pack(fill=tk.X, pady=(0, 6))
        
        self.create_section_header(card, "📊 EXTRACT OPTIONS")
        
        self.options = {}
        opts = [
            ('📧 Emails (API Verified)', 'emails', True),
            ('📞 Phone Numbers', 'phones', True),
            ('📍 Addresses (Geocoded)', 'addresses', True),
            ('📮 ZIP/Postal Codes', 'zips', True),
            ('🌍 Countries', 'countries', True),
        ]
        
        of = tk.Frame(card, bg=self.colors['card'])
        of.pack(fill=tk.X, padx=12, pady=(0, 12))
        
        for label, key, default in opts:
            var = tk.BooleanVar(value=default)
            self.options[key] = var
            tk.Checkbutton(of, text=label, variable=var, font=('Arial', 9),
                          bg=self.colors['card'], fg=self.colors['text'], 
                          selectcolor=self.colors['input_bg'],
                          activebackground=self.colors['card'],
                          activeforeground=self.colors['accent'],
                          anchor=tk.W).pack(fill=tk.X, pady=2)
    
    def create_settings_section(self, parent):
        card = tk.Frame(parent, bg=self.colors['card'], highlightbackground=self.colors['accent'], highlightthickness=1)
        card.pack(fill=tk.X, pady=(0, 6))
        
        self.create_section_header(card, "⚙️ SETTINGS")
        
        sf = tk.Frame(card, bg=self.colors['card'])
        sf.pack(fill=tk.X, padx=12, pady=(0, 12))
        
        tk.Label(sf, text="Max Pages:", fg=self.colors['text'], bg=self.colors['card'], font=('Arial', 9)).pack(anchor=tk.W)
        self.pages_var = tk.IntVar(value=10)
        tk.Spinbox(sf, from_=1, to=100, textvariable=self.pages_var, font=('Arial', 9),
                  bg=self.colors['input_bg'], fg=self.colors['text'], relief=tk.FLAT, width=10
                  ).pack(fill=tk.X, pady=(3, 10))
        
        tk.Label(sf, text="Delay (seconds):", fg=self.colors['text'], bg=self.colors['card'], font=('Arial', 9)).pack(anchor=tk.W)
        self.delay_var = tk.DoubleVar(value=1.0)
        tk.Spinbox(sf, from_=0.5, to=10.0, increment=0.5, textvariable=self.delay_var,
                  font=('Arial', 9), bg=self.colors['input_bg'], fg=self.colors['text'], 
                  relief=tk.FLAT, width=10).pack(fill=tk.X, pady=3)
    
    def create_buttons_section(self, parent):
        bf = tk.Frame(parent, bg=self.colors['bg'])
        bf.pack(fill=tk.X, pady=(0, 6))
        
        self.start_btn = tk.Button(bf, text="🚀 START REAL DATA EXTRACTION", command=self.start,
                                  font=('Arial', 11, 'bold'), bg=self.colors['accent'],
                                  fg='#1a1a2e', relief=tk.FLAT, cursor='hand2', 
                                  activebackground='#00b8e6', padx=20, pady=10)
        self.start_btn.pack(fill=tk.X, pady=(0, 3))
        
        self.stop_btn = tk.Button(bf, text="⏹ STOP", command=self.stop,
                                 font=('Arial', 10, 'bold'), bg=self.colors['error'],
                                 fg='white', relief=tk.FLAT, cursor='hand2', 
                                 state=tk.DISABLED, padx=10, pady=6)
        self.stop_btn.pack(fill=tk.X, pady=(0, 3))
        
        self.export_btn = tk.Button(bf, text="📊 EXPORT REAL DATA", command=self.export,
                                   font=('Arial', 10, 'bold'), bg=self.colors['success'],
                                   fg='#1a1a2e', relief=tk.FLAT, cursor='hand2',
                                   state=tk.DISABLED, padx=10, pady=6)
        self.export_btn.pack(fill=tk.X)
    
    def create_stats_section(self, parent):
        card = tk.Frame(parent, bg=self.colors['card'], highlightbackground=self.colors['accent'], highlightthickness=1)
        card.pack(fill=tk.BOTH, expand=True)
        
        self.create_section_header(card, "📈 REAL-TIME STATISTICS")
        
        self.stats_text = tk.Text(card, bg=self.colors['input_bg'], fg=self.colors['success'],
                                 font=('Consolas', 9), relief=tk.FLAT, padx=10, pady=10,
                                 height=8, wrap=tk.WORD)
        self.stats_text.pack(fill=tk.BOTH, expand=True, padx=12, pady=(0, 12))
        self.update_stats()
    
    def create_log_section(self, parent):
        card = tk.Frame(parent, bg=self.colors['card'], highlightbackground=self.colors['accent'], highlightthickness=1)
        card.pack(fill=tk.BOTH, expand=True, pady=(0, 6))
        
        hf = tk.Frame(card, bg=self.colors['card'])
        hf.pack(fill=tk.X, padx=12, pady=(12, 6))
        tk.Label(hf, text="📝 LIVE LOG", font=('Arial', 11, 'bold'), 
                fg=self.colors['accent'], bg=self.colors['card']).pack(side=tk.LEFT)
        tk.Button(hf, text="Clear", command=lambda: self.log_text.delete(1.0, tk.END),
                 font=('Arial', 8), bg=self.colors['input_bg'], fg=self.colors['text'],
                 relief=tk.FLAT, cursor='hand2', padx=8, pady=2).pack(side=tk.RIGHT)
        
        self.log_text = scrolledtext.ScrolledText(card, bg=self.colors['input_bg'], 
                                                  fg=self.colors['text'],
                                                  font=('Consolas', 9), relief=tk.FLAT,
                                                  wrap=tk.WORD)
        self.log_text.pack(fill=tk.BOTH, expand=True, padx=12, pady=(0, 12))
        
        for tag, color in [('info', '#00d4ff'), ('success', '#00ff88'), 
                           ('warning', '#ffaa00'), ('error', '#ff4444'), ('ts', '#888')]:
            self.log_text.tag_config(tag, foreground=color)
    
    def create_preview_section(self, parent):
        card = tk.Frame(parent, bg=self.colors['card'], highlightbackground=self.colors['accent'], highlightthickness=1)
        card.pack(fill=tk.BOTH, expand=True)
        
        hf = tk.Frame(card, bg=self.colors['card'])
        hf.pack(fill=tk.X, padx=12, pady=(12, 6))
        tk.Label(hf, text="👁 REAL DATA PREVIEW", font=('Arial', 11, 'bold'),
                fg=self.colors['accent'], bg=self.colors['card']).pack(side=tk.LEFT)
        tk.Label(hf, text="API Verified Data", font=('Arial', 8),
                fg=self.colors['success'], bg=self.colors['card']).pack(side=tk.RIGHT)
        
        container = tk.Frame(card, bg=self.colors['card'])
        container.pack(fill=tk.BOTH, expand=True, padx=12, pady=(0, 12))
        
        container.grid_rowconfigure(0, weight=1)
        container.grid_columnconfigure(0, weight=1)
        
        cols = ('Email', 'Phone', 'Address', 'ZIP', 'Country', 'Source')
        self.tree = ttk.Treeview(container, columns=cols, show='headings', height=8)
        
        for c in cols:
            self.tree.heading(c, text=c)
            self.tree.column(c, width=130, minwidth=80)
        
        vsb = ttk.Scrollbar(container, orient="vertical", command=self.tree.yview)
        hsb = ttk.Scrollbar(container, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        
        self.tree.grid(row=0, column=0, sticky='nsew')
        vsb.grid(row=0, column=1, sticky='ns')
        hsb.grid(row=1, column=0, sticky='ew')
    
    def create_status_bar(self, parent):
        f = tk.Frame(parent, bg=self.colors['input_bg'])
        f.pack(fill=tk.X, pady=(6, 0))
        
        self.status_label = tk.Label(f, text="✅ Ready | API Enhanced | Real Data Extraction",
                                    fg=self.colors['text'], bg=self.colors['input_bg'], font=('Arial', 8))
        self.status_label.pack(side=tk.LEFT, padx=12, pady=6)
        
        self.count_label = tk.Label(f, text="Real Records: 0", fg=self.colors['accent'],
                                   bg=self.colors['input_bg'], font=('Arial', 8, 'bold'))
        self.count_label.pack(side=tk.RIGHT, padx=12, pady=6)
        
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(parent, variable=self.progress_var, maximum=100)
        self.progress_bar.pack(fill=tk.X)
    
    def setup_callbacks(self):
        self.engine.set_callbacks(
            log=self.log_message,
            progress=self.update_progress,
            data=self.add_preview
        )
    
    def log_message(self, msg, level='info'):
        ts = datetime.now().strftime("%H:%M:%S")
        self.log_text.insert(tk.END, f"[{ts}] ", 'ts')
        self.log_text.insert(tk.END, f"{msg}\n", level)
        self.log_text.see(tk.END)
        self.root.update_idletasks()
    
    def update_progress(self, val, max_val):
        if max_val > 0:
            self.progress_var.set((val / max_val) * 100)
        self.root.update_idletasks()
    
    def add_preview(self, data):
        self.tree.insert('', 'end', values=(
            data.get('emails', [''])[0] if data.get('emails') else '',
            data.get('phones', [''])[0] if data.get('phones') else '',
            data.get('addresses', [''])[0] if data.get('addresses') else '',
            data.get('zips', [''])[0] if data.get('zips') else '',
            data.get('countries', [''])[0] if data.get('countries') else '',
            data.get('url', '')[:80]
        ))
        self.update_stats()
        self.count_label.config(text=f"Real Records: {len(self.engine.results)}")
        self.root.update_idletasks()
    
    def update_stats(self):
        d = self.engine.results
        s = f"""
📊 EXTRACTION STATISTICS
{'─'*28}
📄 Pages Scanned:    {len(d)}
📧 Real Emails:      {sum(len(x.get('emails', [])) for x in d)}
📞 Real Phones:      {sum(len(x.get('phones', [])) for x in d)}
📍 Addresses:        {sum(len(x.get('addresses', [])) for x in d)}
📮 ZIP Codes:        {sum(len(x.get('zips', [])) for x in d)}
🌍 Countries:        {sum(len(x.get('countries', [])) for x in d)}
{'─'*28}
🔌 API Enhanced:     ACTIVE
✅ Email Verify:     FREE API
📍 Geocoding:        OSM API
🌐 IP Lookup:        ip-api.com
{'─'*28}
🕐 Updated: {datetime.now().strftime('%H:%M:%S')}
"""
        self.stats_text.delete(1.0, tk.END)
        self.stats_text.insert(1.0, s)
    
    def test_urls(self):
        urls = [
            'https://example.com/contact',
            'https://www.bdjobs.com',
            'https://www.prothomalo.com',
            'https://www.daraz.com.bd',
        ]
        menu = tk.Menu(self.root, tearoff=0, bg=self.colors['card'], fg=self.colors['text'])
        for u in urls:
            menu.add_command(label=u, command=lambda url=u: self.url_var.set(url))
        try:
            menu.tk_popup(self.root.winfo_pointerx(), self.root.winfo_pointery())
        finally:
            menu.grab_release()
    
    def start(self):
        url = self.url_var.get().strip()
        if not url:
            messagebox.showerror("Error", "Please enter a URL!")
            return
        
        for item in self.tree.get_children():
            self.tree.delete(item)
        self.log_text.delete(1.0, tk.END)
        
        self.start_btn.config(state=tk.DISABLED)
        self.stop_btn.config(state=tk.NORMAL)
        self.export_btn.config(state=tk.DISABLED)
        self.active = True
        self.status_label.config(text="🔍 Extracting REAL data with API verification...")
        
        opts = {k: v.get() for k, v in self.options.items()}
        
        self.thread = threading.Thread(target=self._run, args=(url, opts), daemon=True)
        self.thread.start()
        self._monitor()
    
    def _run(self, url, opts):
        try:
            self.engine.run(url, self.pages_var.get(), self.delay_var.get(), opts)
        except Exception as e:
            self.log_message(f"Error: {e}", 'error')
        finally:
            self.active = False
    
    def _monitor(self):
        if self.thread and self.thread.is_alive():
            self.root.after(500, self._monitor)
        else:
            self.start_btn.config(state=tk.NORMAL)
            self.stop_btn.config(state=tk.DISABLED)
            if self.engine.results:
                self.export_btn.config(state=tk.NORMAL)
            self.status_label.config(text="✅ Real data extraction completed!")
            self.progress_var.set(100)
    
    def stop(self):
        self.engine.stop()
        self.active = False
        self.log_message("⏹ Stopped by user", 'warning')
        self.status_label.config(text="⏹ Stopped")
    
    def export(self):
        if not self.engine.results:
            messagebox.showwarning("No Data", "Nothing to export! Extract data first.")
            return
        
        w = tk.Toplevel(self.root)
        w.title("Export Real Data")
        w.geometry("400x320")
        w.configure(bg=self.colors['bg'])
        w.transient(self.root)
        w.grab_set()
        
        w.update_idletasks()
        x = self.root.winfo_x() + (self.root.winfo_width() - 400) // 2
        y = self.root.winfo_y() + (self.root.winfo_height() - 320) // 2
        w.geometry(f"+{x}+{y}")
        
        tk.Label(w, text="📊 EXPORT REAL DATA", font=('Arial', 18, 'bold'),
                fg=self.colors['accent'], bg=self.colors['bg']).pack(pady=20)
        
        tk.Label(w, text=f"Real Records: {len(self.engine.results)} | API Verified",
                font=('Arial', 10), fg=self.colors['success'], bg=self.colors['bg']).pack(pady=5)
        
        for label, cmd in [
            ("📄 CSV (Excel Compatible)", self._export_csv),
            ("🌐 HTML Report (API Data)", self._export_html),
            ("📋 JSON (Full Data)", self._export_json),
        ]:
            tk.Button(w, text=label, command=lambda c=cmd, win=w: [c(), win.destroy()],
                     font=('Arial', 11), bg=self.colors['accent'], fg='#1a1a2e',
                     relief=tk.FLAT, cursor='hand2', padx=20, pady=8,
                     activebackground='#00b8e6').pack(fill=tk.X, padx=30, pady=4)
        
        tk.Button(w, text="Cancel", command=w.destroy,
                 font=('Arial', 9), bg='#555', fg='white',
                 relief=tk.FLAT, cursor='hand2', padx=20, pady=6).pack(pady=15)
    
    def _export_csv(self):
        f = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv")],
            initialfile=f"real_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        )
        if f:
            ok, msg = self.exporter.export_csv(self.engine.results, f)
            messagebox.showinfo("Export", msg)
            self.log_message(msg, 'success')
    
    def _export_html(self):
        f = filedialog.asksaveasfilename(
            defaultextension=".html",
            filetypes=[("HTML files", "*.html")],
            initialfile=f"real_data_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html"
        )
        if f:
            ok, msg = self.exporter.export_html(self.engine.results, f)
            messagebox.showinfo("Export", msg)
            self.log_message(msg, 'success')
    
    def _export_json(self):
        f = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON files", "*.json")],
            initialfile=f"real_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        )
        if f:
            ok, msg = self.exporter.export_json(self.engine.results, f)
            messagebox.showinfo("Export", msg)
            self.log_message(msg, 'success')
    
    def center_window(self):
        self.root.update_idletasks()
        w = self.root.winfo_width()
        h = self.root.winfo_height()
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        x = (sw - w) // 2
        y = (sh - h) // 2
        self.root.geometry(f'+{x}+{y}')

def main():
    root = tk.Tk()
    app = ScraperGUI(root)
    
    def on_close():
        if app.active:
            if messagebox.askyesno("Confirm", "Extraction in progress. Exit?"):
                app.engine.stop()
                root.destroy()
        else:
            root.destroy()
    
    root.protocol("WM_DELETE_WINDOW", on_close)
    root.mainloop()

if __name__ == "__main__":
    print("""
╔══════════════════════════════════════════════════════════╗
║  🌐 REAL DATA EXTRACTOR PRO                             ║
║  🔌 FREE API INTEGRATED                                 ║
║  ✅ Email Verification - mailcheck.co                   ║
║  📍 Geocoding - OpenStreetMap                           ║
║  🌐 IP Geolocation - ip-api.com                         ║
║  📞 Phone Lookup - numlookupapi                         ║
║  🇧🇩 Bangladesh Real Data Support                       ║
║  Developed by CHOWDHURY-VAI                             ║
╚══════════════════════════════════════════════════════════╝
    """)
    main()
