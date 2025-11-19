#!/usr/bin/env python3
"""
Network Status Detector
Detects network connectivity and provides fallback mechanisms for offline operation
"""

import socket
import urllib.request
import urllib.error
from typing import Optional, Dict, Any
import logging
import time

logger = logging.getLogger(__name__)


class NetworkDetector:
    """Detects network connectivity status"""

    def __init__(self, timeout: int = 5):
        """
        Initialize network detector

        Args:
            timeout: Timeout for network checks in seconds
        """
        self.timeout = timeout
        self._last_check_time = 0
        self._last_status = None
        self._check_interval = 30  # Check network status every 30 seconds

    def check_internet_connection(self) -> bool:
        """
        Check if internet connection is available

        Returns:
            True if internet is available, False otherwise
        """
        try:
            # Try to connect to a reliable host
            # Use Chinese services for better connectivity detection in China
            test_hosts = [
                'www.baidu.com',      # Most reliable in China
                'www.qq.com',         # Tencent
                'www.163.com',        # NetEase
                'www.sina.com.cn',    # Sina
                '8.8.8.8',           # Google DNS (as fallback)
                '1.1.1.1'            # Cloudflare DNS (as fallback)
            ]

            for host in test_hosts:
                try:
                    # Try to establish a TCP connection
                    sock = socket.create_connection((host, 80), timeout=self.timeout)
                    sock.close()
                    logger.debug(f"Network connection successful via {host}")
                    return True
                except (socket.timeout, socket.error, OSError):
                    continue

            # If TCP connections fail, try HTTP request
            try:
                urllib.request.urlopen('http://www.baidu.com', timeout=self.timeout)
                logger.debug("Network connection successful via HTTP")
                return True
            except (urllib.error.URLError, socket.timeout, OSError):
                pass

            return False

        except Exception as e:
            logger.error(f"Network check failed: {e}")
            return False

    def check_dns_resolution(self) -> bool:
        """
        Check if DNS resolution is working

        Returns:
            True if DNS resolution works, False otherwise
        """
        try:
            # Try to resolve a domain name
            socket.gethostbyname('www.baidu.com')
            return True
        except socket.gaierror:
            return False
        except Exception as e:
            logger.error(f"DNS check failed: {e}")
            return False

    def get_network_status(self, force_check: bool = False) -> Dict[str, Any]:
        """
        Get comprehensive network status

        Args:
            force_check: Force a new check even if recent check was done

        Returns:
            Dictionary with network status information
        """
        current_time = time.time()

        # Use cached result if recent check was done
        if not force_check and (current_time - self._last_check_time) < self._check_interval:
            if self._last_status is not None:
                return self._last_status

        # Perform network checks
        internet_available = self.check_internet_connection()
        dns_working = self.check_dns_resolution()

        status = {
            'internet_available': internet_available,
            'dns_working': dns_working,
            'timestamp': current_time,
            'overall_status': 'online' if internet_available else 'offline'
        }

        # Cache the result
        self._last_status = status
        self._last_check_time = current_time

        logger.info(f"Network status: {status['overall_status']} (Internet: {internet_available}, DNS: {dns_working})")

        return status

    def is_online(self, force_check: bool = False) -> bool:
        """
        Check if the system is online

        Args:
            force_check: Force a new check even if recent check was done

        Returns:
            True if online, False if offline
        """
        status = self.get_network_status(force_check=force_check)
        return status['internet_available']

    def wait_for_network(self, max_wait_time: int = 60, check_interval: int = 5) -> bool:
        """
        Wait for network to become available

        Args:
            max_wait_time: Maximum time to wait in seconds
            check_interval: Interval between checks in seconds

        Returns:
            True if network became available, False if timeout reached
        """
        start_time = time.time()

        logger.info("Waiting for network connection...")

        while (time.time() - start_time) < max_wait_time:
            if self.is_online(force_check=True):
                logger.info("Network connection established")
                return True

            logger.debug(f"Network not available, waiting {check_interval} seconds...")
            time.sleep(check_interval)

        logger.warning(f"Network not available after {max_wait_time} seconds")
        return False

    def get_best_available_hosts(self) -> list:
        """
        Get a list of hosts that are currently accessible

        Returns:
            List of accessible hostnames
        """
        accessible_hosts = []
        test_hosts = [
            ('www.baidu.com', 'Baidu'),
            ('www.qq.com', 'QQ'),
            ('www.163.com', 'NetEase'),
            ('www.sina.com.cn', 'Sina'),
            ('www.bing.com', 'Bing'),
            ('www.duckduckgo.com', 'DuckDuckGo')
        ]

        for host, name in test_hosts:
            try:
                sock = socket.create_connection((host, 80), timeout=3)
                sock.close()
                accessible_hosts.append(host)
                logger.debug(f"Host {name} ({host}) is accessible")
            except (socket.timeout, socket.error, OSError):
                logger.debug(f"Host {name} ({host}) is not accessible")
                continue

        return accessible_hosts

    def get_connection_quality(self) -> str:
        """
        Estimate connection quality based on response time

        Returns:
            Connection quality string: 'good', 'fair', 'poor', or 'offline'
        """
        if not self.is_online():
            return 'offline'

        try:
            start_time = time.time()
            urllib.request.urlopen('http://www.baidu.com', timeout=5)
            response_time = time.time() - start_time

            if response_time < 1.0:
                return 'good'
            elif response_time < 3.0:
                return 'fair'
            else:
                return 'poor'

        except Exception as e:
            logger.error(f"Connection quality check failed: {e}")
            return 'offline'

    def reset_cache(self):
        """Reset the cached network status"""
        self._last_status = None
        self._last_check_time = 0
        logger.debug("Network status cache reset")