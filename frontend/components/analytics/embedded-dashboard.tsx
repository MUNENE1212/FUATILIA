/**
 * Embedded Dashboard Component
 *
 * A React component for securely embedding Metabase dashboards
 * with loading states, error handling, and responsive sizing.
 */

'use client';

import React, { useEffect, useState, useRef, useCallback } from 'react';
import { Loader2, AlertCircle, RefreshCw, Maximize2, Minimize2 } from 'lucide-react';
import { Button } from '@/components/ui/button';

// Dashboard types from embedding library
type DashboardType = 'sales' | 'inventory' | 'financial' | 'customers' | 'executive';

interface EmbeddedDashboardProps {
  /** Type of dashboard to embed */
  dashboardType: DashboardType;
  /** Current tenant ID for multi-tenant isolation */
  tenantId: string;
  /** Dashboard title to display */
  title?: string;
  /** Height of the iframe (default: 800px) */
  height?: string | number;
  /** Show dashboard title bar */
  showTitle?: boolean;
  /** Show fullscreen toggle */
  showFullscreenToggle?: boolean;
  /** Show refresh button */
  showRefresh?: boolean;
  /** Theme for the dashboard */
  theme?: 'light' | 'dark' | 'transparent';
  /** Filter parameters */
  filters?: {
    dateRange?: string;
    category?: string;
    paymentMethod?: string;
    stockStatus?: string;
    accountId?: string;
    customerType?: string;
    period?: string;
  };
  /** Callback when dashboard loads */
  onLoad?: () => void;
  /** Callback when dashboard errors */
  onError?: (error: Error) => void;
  /** Additional CSS classes */
  className?: string;
}

interface DashboardState {
  isLoading: boolean;
  error: string | null;
  embedUrl: string | null;
  isFullscreen: boolean;
  lastRefresh: Date | null;
}

/**
 * Embedded Dashboard Component
 *
 * Provides a secure iframe-based embed for Metabase dashboards
 * with automatic token refresh, loading states, and error handling.
 */
export function EmbeddedDashboard({
  dashboardType,
  tenantId,
  title,
  height = 800,
  showTitle = true,
  showFullscreenToggle = true,
  showRefresh = true,
  theme = 'light',
  filters = {},
  onLoad,
  onError,
  className = '',
}: EmbeddedDashboardProps): React.JSX.Element {
  const iframeRef = useRef<HTMLIFrameElement>(null);
  const containerRef = useRef<HTMLDivElement>(null);

  const [state, setState] = useState<DashboardState>({
    isLoading: true,
    error: null,
    embedUrl: null,
    isFullscreen: false,
    lastRefresh: null,
  });

  /**
   * Fetch embed URL from API with JWT token
   */
  const fetchEmbedUrl = useCallback(async (): Promise<void> => {
    setState(prev => ({ ...prev, isLoading: true, error: null }));

    try {
      // Build query parameters
      const params = new URLSearchParams({
        dashboard_type: dashboardType,
        tenant_id: tenantId,
        ...Object.fromEntries(
          Object.entries(filters).filter(([_, v]) => v !== undefined)
        ),
      });

      // Fetch signed embed URL from backend
      const response = await fetch(`/api/v1/analytics/embed/${dashboardType}?${params}`);

      if (!response.ok) {
        throw new Error(`Failed to get embed URL: ${response.statusText}`);
      }

      const data = await response.json();

      if (!data.embed_url) {
        throw new Error('No embed URL returned from API');
      }

      setState(prev => ({
        ...prev,
        embedUrl: data.embed_url,
        isLoading: false,
        lastRefresh: new Date(),
      }));
    } catch (err) {
      const error = err instanceof Error ? err : new Error('Unknown error');
      setState(prev => ({
        ...prev,
        isLoading: false,
        error: error.message,
      }));
      onError?.(error);
    }
  }, [dashboardType, tenantId, filters, onError]);

  /**
   * Handle iframe load event
   */
  const handleIframeLoad = useCallback((): void => {
    setState(prev => ({ ...prev, isLoading: false }));
    onLoad?.();
  }, [onLoad]);

  /**
   * Refresh dashboard
   */
  const handleRefresh = useCallback((): void => {
    // Re-fetch embed URL with fresh token
    fetchEmbedUrl();
  }, [fetchEmbedUrl]);

  /**
   * Toggle fullscreen mode
   */
  const toggleFullscreen = useCallback((): void => {
    if (!containerRef.current) return;

    if (!document.fullscreenElement) {
      containerRef.current.requestFullscreen();
      setState(prev => ({ ...prev, isFullscreen: true }));
    } else {
      document.exitFullscreen();
      setState(prev => ({ ...prev, isFullscreen: false }));
    }
  }, []);

  /**
   * Handle messages from iframe (for communication)
   */
  useEffect(() => {
    const handleMessage = (event: MessageEvent): void => {
      // Only accept messages from Metabase origin
      const metabaseUrl = process.env.NEXT_PUBLIC_METABASE_URL;
      if (event.origin !== metabaseUrl) return;

      // Handle specific message types
      if (event.data?.type === 'metabase:ready') {
        handleIframeLoad();
      }
    };

    window.addEventListener('message', handleMessage);
    return () => window.removeEventListener('message', handleMessage);
  }, [handleIframeLoad]);

  /**
   * Auto-refresh token before expiration (every 9 minutes)
   */
  useEffect(() => {
    const refreshInterval = setInterval(
      () => {
        fetchEmbedUrl();
      },
      9 * 60 * 1000
    ); // 9 minutes

    return () => clearInterval(refreshInterval);
  }, [fetchEmbedUrl]);

  /**
   * Fetch embed URL on mount and when dependencies change
   */
  useEffect(() => {
    fetchEmbedUrl();
  }, [fetchEmbedUrl]);

  /**
   * Get dashboard display name
   */
  const getDashboardDisplayName = (): string => {
    const names: Record<DashboardType, string> = {
      sales: 'Sales Analytics',
      inventory: 'Inventory Analytics',
      financial: 'Financial Analytics',
      customers: 'Customer Analytics',
      executive: 'Executive Summary',
    };
    return title || names[dashboardType];
  };

  /**
   * Render loading state
   */
  if (state.isLoading && !state.embedUrl) {
    return (
      <div
        className={`flex flex-col items-center justify-center bg-gray-50 rounded-lg ${className}`}
        style={{ height: typeof height === 'number' ? `${height}px` : height }}
      >
        <Loader2 className="h-12 w-12 animate-spin text-blue-600 mb-4" />
        <p className="text-gray-600 text-sm">Loading {getDashboardDisplayName()}...</p>
      </div>
    );
  }

  /**
   * Render error state
   */
  if (state.error && !state.embedUrl) {
    return (
      <div
        className={`flex flex-col items-center justify-center bg-red-50 rounded-lg border border-red-200 ${className}`}
        style={{ height: typeof height === 'number' ? `${height}px` : height }}
      >
        <AlertCircle className="h-12 w-12 text-red-500 mb-4" />
        <p className="text-red-700 font-medium mb-2">Failed to load dashboard</p>
        <p className="text-red-600 text-sm mb-4">{state.error}</p>
        <Button
          onClick={handleRefresh}
          variant="outline"
          className="flex items-center gap-2"
        >
          <RefreshCw className="h-4 w-4" />
          Try Again
        </Button>
      </div>
    );
  }

  return (
    <div
      ref={containerRef}
      className={`embedded-dashboard relative ${state.isFullscreen ? 'bg-white' : ''} ${className}`}
    >
      {/* Title bar with actions */}
      {showTitle && (
        <div className="flex items-center justify-between px-4 py-3 bg-white border-b border-gray-200 rounded-t-lg">
          <h2 className="text-lg font-semibold text-gray-800">
            {getDashboardDisplayName()}
          </h2>
          <div className="flex items-center gap-2">
            {state.lastRefresh && (
              <span className="text-xs text-gray-500 mr-2">
                Last updated: {state.lastRefresh.toLocaleTimeString()}
              </span>
            )}
            {showRefresh && (
              <Button
                onClick={handleRefresh}
                variant="ghost"
                size="sm"
                className="h-8 w-8 p-0"
                title="Refresh dashboard"
                disabled={state.isLoading}
              >
                <RefreshCw
                  className={`h-4 w-4 ${state.isLoading ? 'animate-spin' : ''}`}
                />
              </Button>
            )}
            {showFullscreenToggle && (
              <Button
                onClick={toggleFullscreen}
                variant="ghost"
                size="sm"
                className="h-8 w-8 p-0"
                title={state.isFullscreen ? 'Exit fullscreen' : 'Enter fullscreen'}
              >
                {state.isFullscreen ? (
                  <Minimize2 className="h-4 w-4" />
                ) : (
                  <Maximize2 className="h-4 w-4" />
                )}
              </Button>
            )}
          </div>
        </div>
      )}

      {/* Loading overlay */}
      {state.isLoading && (
        <div className="absolute inset-0 flex items-center justify-center bg-white/80 z-10">
          <Loader2 className="h-8 w-8 animate-spin text-blue-600" />
        </div>
      )}

      {/* Embedded iframe */}
      {state.embedUrl && (
        <iframe
          ref={iframeRef}
          src={state.embedUrl}
          className={`w-full border-0 ${
            showTitle ? 'rounded-b-lg' : 'rounded-lg'
          }`}
          style={{
            height: showTitle
              ? `calc(${typeof height === 'number' ? `${height}px` : height} - 53px)`
              : typeof height === 'number'
                ? `${height}px`
                : height,
          }}
          onLoad={handleIframeLoad}
          allowFullScreen
          title={getDashboardDisplayName()}
        />
      )}

      {/* Error toast (shown when there's an error but we still have a URL) */}
      {state.error && state.embedUrl && (
        <div className="absolute bottom-4 right-4 bg-red-100 border border-red-300 rounded-lg p-3 shadow-lg z-20">
          <div className="flex items-center gap-2">
            <AlertCircle className="h-4 w-4 text-red-600" />
            <span className="text-sm text-red-700">Dashboard may be outdated</span>
            <Button
              onClick={handleRefresh}
              variant="ghost"
              size="sm"
              className="h-6 px-2 text-xs"
            >
              Refresh
            </Button>
          </div>
        </div>
      )}
    </div>
  );
}

/**
 * Dashboard Grid Component
 * Displays multiple embedded dashboards in a grid layout
 */
interface DashboardGridProps {
  tenantId: string;
  dashboards: DashboardType[];
  columns?: 1 | 2 | 3;
  height?: number;
  className?: string;
}

export function DashboardGrid({
  tenantId,
  dashboards,
  columns = 2,
  height = 600,
  className = '',
}: DashboardGridProps): React.JSX.Element {
  const gridCols = {
    1: 'grid-cols-1',
    2: 'grid-cols-1 lg:grid-cols-2',
    3: 'grid-cols-1 lg:grid-cols-2 xl:grid-cols-3',
  };

  return (
    <div className={`grid gap-6 ${gridCols[columns]} ${className}`}>
      {dashboards.map(dashboardType => (
        <EmbeddedDashboard
          key={dashboardType}
          dashboardType={dashboardType}
          tenantId={tenantId}
          height={height}
        />
      ))}
    </div>
  );
}

export default EmbeddedDashboard;
