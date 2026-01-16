"""
Diagnostic module to verify browser fingerprint and proxy status.
"""
import logging
import json
import time
from typing import Dict, Any, Optional
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

logger = logging.getLogger(__name__)


class BrowserDiagnostic:
    """Comprehensive browser diagnostic tool for detecting bot protection triggers."""
    
    def __init__(self, driver: WebDriver):
        self.driver = driver
        
    def get_effective_user_agent(self) -> str:
        """Get the actual User-Agent seen by websites."""
        try:
            # Method 1: Via navigator.userAgent
            ua_js = "return navigator.userAgent;"
            ua_1 = self.driver.execute_script(ua_js)
            
            # Method 2: Via HTTP headers (using httpbin)
            self.driver.get("https://httpbin.org/user-agent")
            WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.TAG_NAME, "pre"))
            )
            ua_2 = json.loads(self.driver.find_element(By.TAG_NAME, "pre").text)["user-agent"]
            
            logger.info(f"User-Agent (JS): {ua_1}")
            logger.info(f"User-Agent (HTTP): {ua_2}")
            
            return ua_2 if ua_2 else ua_1
        except Exception as e:
            logger.error(f"Failed to get User-Agent: {e}")
            return "Unknown"
    
    def get_public_ip(self) -> Dict[str, str]:
        """Get public IP and geolocation info."""
        ip_info = {"ip": "Unknown", "country": "Unknown", "proxy": "Unknown"}
        
        try:
            # Method 1: Basic IP check
            self.driver.get("https://httpbin.org/ip")
            WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.TAG_NAME, "pre"))
            )
            ip_data = json.loads(self.driver.find_element(By.TAG_NAME, "pre").text)
            ip_info["ip"] = ip_data.get("origin", "Unknown")
            
            # Method 2: Detailed IP info with proxy detection
            self.driver.get("https://ipinfo.io/json")
            WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.TAG_NAME, "pre"))
            )
            detailed_info = json.loads(self.driver.find_element(By.TAG_NAME, "pre").text)
            ip_info.update({
                "country": detailed_info.get("country", "Unknown"),
                "region": detailed_info.get("region", "Unknown"),
                "org": detailed_info.get("org", "Unknown"),
                "proxy": "Yes" if any(keyword in detailed_info.get("org", "").lower() 
                                   for keyword in ["proxy", "vpn", "hosting", "cloud"]) else "No"
            })
            
            logger.info(f"Public IP: {ip_info['ip']}")
            logger.info(f"Location: {ip_info['country']}, {ip_info['region']}")
            logger.info(f"ISP: {ip_info['org']}")
            logger.info(f"Proxy detected: {ip_info['proxy']}")
            
        except Exception as e:
            logger.error(f"Failed to get IP info: {e}")
            
        return ip_info
    
    def check_proxy_status(self) -> Dict[str, Any]:
        """Check if proxy is actually working."""
        proxy_status = {"active": False, "leak": False, "details": "Unknown"}
        
        try:
            # Check for IP leaks through multiple services
            services = [
                "https://httpbin.org/ip",
                "https://api.ipify.org?format=json",
                "https://ipinfo.io/json"
            ]
            
            ips = []
            for service in services:
                try:
                    self.driver.get(service)
                    WebDriverWait(self.driver, 10).until(
                        EC.presence_of_element_located((By.TAG_NAME, "pre"))
                    )
                    
                    if "json" in service:
                        data = json.loads(self.driver.find_element(By.TAG_NAME, "pre").text)
                        if "origin" in data:
                            ips.append(data["origin"])
                        elif "ip" in data:
                            ips.append(data["ip"])
                    else:
                        # Plain text response
                        text = self.driver.find_element(By.TAG_NAME, "pre").text
                        ips.append(text.strip())
                        
                except Exception as e:
                    logger.warning(f"Failed to check IP via {service}: {e}")
                    continue
            
            # Check if all IPs are the same (no leak)
            if len(set(ips)) <= 1:
                proxy_status["active"] = True
                proxy_status["details"] = f"Consistent IP: {ips[0] if ips else 'Unknown'}"
            else:
                proxy_status["leak"] = True
                proxy_status["details"] = f"IP leak detected: {ips}"
            
            # Additional proxy check via WebRTC
            webrtc_js = """
            return new Promise((resolve) => {
                const pc = new RTCPeerConnection({iceServers: [{urls: 'stun:stun.l.google.com:19302'}]});
                pc.createDataChannel('');
                pc.createOffer().then(offer => pc.setLocalDescription(offer))
                .then(() => {
                    setTimeout(() => {
                        const lines = pc.localDescription.sdp.split('\\n');
                        const ips = lines.filter(line => line.includes('c=IN')).map(line => line.split(' ')[2]);
                        resolve(ips);
                    }, 1000);
                });
            });
            """
            
            try:
                webrtc_ips = self.driver.execute_script(webrtc_js)
                if webrtc_ips and len(webrtc_ips) > 0:
                    logger.info(f"WebRTC IPs: {webrtc_ips}")
                    # Check if WebRTC IP matches HTTP IP
                    if ips and webrtc_ips[0] not in ips[0]:
                        proxy_status["leak"] = True
                        proxy_status["details"] += f" | WebRTC leak: {webrtc_ips}"
            except Exception as e:
                logger.debug(f"WebRTC check failed: {e}")
                
        except Exception as e:
            logger.error(f"Proxy status check failed: {e}")
            
        return proxy_status
    
    def check_browser_fingerprints(self) -> Dict[str, Any]:
        """Check common browser fingerprinting vectors."""
        fingerprints = {}
        
        try:
            # Check webdriver property
            webdriver_js = "return navigator.webdriver;"
            fingerprints["webdriver"] = self.driver.execute_script(webdriver_js)
            
            # Check chrome runtime
            chrome_js = "return !!window.chrome;"
            fingerprints["chrome_runtime"] = self.driver.execute_script(chrome_js)
            
            # Check permissions
            permissions_js = """
            return navigator.permissions.query({name: 'notifications'}).then(result => result.state);
            """
            try:
                fingerprints["notifications"] = self.driver.execute_script(permissions_js)
            except:
                fingerprints["notifications"] = "Error"
            
            # Check plugins
            plugins_js = "return navigator.plugins.length;"
            fingerprints["plugins_count"] = self.driver.execute_script(plugins_js)
            
            # Check languages
            languages_js = "return navigator.languages;"
            fingerprints["languages"] = self.driver.execute_script(languages_js)
            
            # Check canvas fingerprint
            canvas_js = """
            const canvas = document.createElement('canvas');
            const ctx = canvas.getContext('2d');
            ctx.textBaseline = 'top';
            ctx.font = '14px Arial';
            ctx.fillText('Browser fingerprint test', 2, 2);
            return canvas.toDataURL().slice(-50);
            """
            fingerprints["canvas_fingerprint"] = self.driver.execute_script(canvas_js)
            
            # Check WebGL
            webgl_js = """
            const canvas = document.createElement('canvas');
            const gl = canvas.getContext('webgl');
            if (!gl) return 'No WebGL';
            return gl.getParameter(gl.VENDOR) + ' | ' + gl.getParameter(gl.RENDERER);
            """
            fingerprints["webgl"] = self.driver.execute_script(webgl_js)
            
            logger.info("Browser fingerprints collected:")
            for key, value in fingerprints.items():
                logger.info(f"  {key}: {value}")
                
        except Exception as e:
            logger.error(f"Fingerprint check failed: {e}")
            
        return fingerprints
    
    def run_bot_detection_tests(self) -> Dict[str, Any]:
        """Test against known bot detection pages."""
        test_results = {}
        
        try:
            # Test 1: CreepJS (comprehensive fingerprinting)
            logger.info("Testing against CreepJS...")
            self.driver.get("https://abrahamjuliot.github.io/creepjs/")
            time.sleep(5)  # Wait for page to load
            
            try:
                # Check if we're blocked or showing suspicious results
                blocked_elements = self.driver.find_elements(By.XPATH, "//*[contains(text(), 'bot') or contains(text(), 'automation') or contains(text(), 'selenium')]")
                test_results["creepjs_blocked"] = len(blocked_elements) > 0
                test_results["creepjs_status"] = "Blocked" if blocked_elements else "Passed"
            except Exception as e:
                test_results["creepjs_status"] = f"Error: {e}"
            
            # Test 2: FingerprintJS
            logger.info("Testing against FingerprintJS demo...")
            self.driver.get("https://fingerprintjs.github.io/fingerprintjs/")
            time.sleep(3)
            
            try:
                # Look for fingerprint generation
                fp_element = self.driver.find_element(By.ID, "fingerprint")
                test_results["fingerprintjs_generated"] = fp_element.text != "Loading..."
                test_results["fingerprintjs_status"] = "Generated" if fp_element.text != "Loading..." else "Failed"
            except Exception as e:
                test_results["fingerprintjs_status"] = f"Error: {e}"
            
            # Test 3: Sannysoft detector
            logger.info("Testing against Sannysoft detector...")
            self.driver.get("https://sannysoft.com/check-headless/")
            time.sleep(3)
            
            try:
                # Check detection results
                results = self.driver.find_elements(By.CLASS_NAME, "result")
                test_results["sannysoft_results"] = [r.text for r in results]
                test_results["sannysoft_detected"] = any("detected" in r.text.lower() for r in results)
            except Exception as e:
                test_results["sannysoft_status"] = f"Error: {e}"
                
        except Exception as e:
            logger.error(f"Bot detection tests failed: {e}")
            
        return test_results
    
    def run_full_diagnostic(self) -> Dict[str, Any]:
        """Run complete diagnostic suite."""
        logger.info("Starting comprehensive browser diagnostic...")
        
        results = {
            "timestamp": time.time(),
            "user_agent": self.get_effective_user_agent(),
            "ip_info": self.get_public_ip(),
            "proxy_status": self.check_proxy_status(),
            "fingerprints": self.check_browser_fingerprints(),
            "bot_tests": self.run_bot_detection_tests()
        }
        
        # Summary
        issues = []
        if results["fingerprints"].get("webdriver") is not None:
            issues.append("WebDriver property detected")
        if results["proxy_status"].get("leak"):
            issues.append("Proxy leak detected")
        if results["bot_tests"].get("creepjs_blocked"):
            issues.append("Blocked by CreepJS")
        if results["bot_tests"].get("sannysoft_detected"):
            issues.append("Detected by Sannysoft")
        
        results["summary"] = {
            "issues": issues,
            "risk_level": "High" if len(issues) > 2 else "Medium" if len(issues) > 0 else "Low"
        }
        
        logger.info(f"Diagnostic complete. Risk level: {results['summary']['risk_level']}")
        if issues:
            logger.warning(f"Issues found: {', '.join(issues)}")
        else:
            logger.info("No major issues detected")
        
        return results


def run_diagnostic_and_log(driver: WebDriver) -> Dict[str, Any]:
    """Convenience function to run diagnostic and log results."""
    diagnostic = BrowserDiagnostic(driver)
    results = diagnostic.run_full_diagnostic()
    
    # Log detailed results
    logger.info("=" * 60)
    logger.info("BROWSER DIAGNOSTIC RESULTS")
    logger.info("=" * 60)
    logger.info(f"User-Agent: {results['user_agent']}")
    logger.info(f"Public IP: {results['ip_info']['ip']} ({results['ip_info']['country']})")
    logger.info(f"Proxy Status: {results['proxy_status']['details']}")
    logger.info(f"Risk Level: {results['summary']['risk_level']}")
    
    if results['summary']['issues']:
        logger.warning(f"Issues: {', '.join(results['summary']['issues'])}")
    
    logger.info("=" * 60)
    
    return results
