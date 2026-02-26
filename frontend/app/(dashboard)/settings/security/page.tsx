/**
 * Security Settings Page
 *
 * Allows users to manage security settings including two-factor
 * authentication, session management, and login history.
 *
 * WHY: A dedicated security settings page provides users with
 * control over account security and visibility into account activity.
 */

'use client';

import * as React from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { settingsAPI } from '@/lib/api-client';
import type { ActiveSession, LoginHistoryItem } from '@/lib/types/settings';
import { PageWrapper } from '@/components/dashboard/page-wrapper';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { Dialog, DialogFooter } from '@/components/ui/dialog';
import {
  Shield,
  ShieldCheck,
  Smartphone,
  Monitor,
  Smartphone as MobileIcon,
  Tablet,
  MapPin,
  Clock,
  LogOut,
  AlertCircle,
  Check,
  Key,
  History,
  ExternalLink,
} from 'lucide-react';

/**
 * Get device icon based on device type
 */
function getDeviceIcon(device: string): React.ComponentType<{ className?: string }> {
  const deviceLower = device.toLowerCase();
  if (deviceLower.includes('mobile') || deviceLower.includes('android') || deviceLower.includes('iphone')) {
    return MobileIcon;
  }
  if (deviceLower.includes('tablet') || deviceLower.includes('ipad')) {
    return Tablet;
  }
  return Monitor;
}

/**
 * Format relative time
 */
function formatRelativeTime(dateString: string): string {
  const date = new Date(dateString);
  const now = new Date();
  const diffMs = now.getTime() - date.getTime();
  const diffMins = Math.floor(diffMs / (1000 * 60));
  const diffHours = Math.floor(diffMs / (1000 * 60 * 60));
  const diffDays = Math.floor(diffMs / (1000 * 60 * 60 * 24));

  if (diffMins < 1) return 'Just now';
  if (diffMins < 60) return `${diffMins} min ago`;
  if (diffHours < 24) return `${diffHours} hour${diffHours > 1 ? 's' : ''} ago`;
  if (diffDays < 7) return `${diffDays} day${diffDays > 1 ? 's' : ''} ago`;
  return date.toLocaleDateString();
}

export default function SecuritySettingsPage() {
  const queryClient = useQueryClient();

  // State
  const [show2FADialog, setShow2FADialog] = React.useState(false);
  const [showTerminateDialog, setShowTerminateDialog] = React.useState(false);
  const [sessionToTerminate, setSessionToTerminate] = React.useState<ActiveSession | null>(null);

  // Fetch security settings
  const { data: securityData, isLoading: securityLoading } = useQuery({
    queryKey: ['security-settings'],
    queryFn: () => settingsAPI.getSecuritySettings(),
  });

  // Fetch active sessions
  const { data: sessionsData, isLoading: sessionsLoading } = useQuery({
    queryKey: ['active-sessions'],
    queryFn: () => settingsAPI.getActiveSessions(),
  });

  // Fetch login history
  const { data: historyData, isLoading: historyLoading } = useQuery({
    queryKey: ['login-history'],
    queryFn: () => settingsAPI.getLoginHistory({ limit: 10 }),
  });

  const securitySettings = securityData?.data;
  const sessions = sessionsData?.data || [];
  const loginHistory = historyData?.data || [];

  // Enable 2FA mutation
  const enable2FAMutation = useMutation({
    mutationFn: (method: 'sms' | 'app') => settingsAPI.enableTwoFactor(method),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['security-settings'] });
      setShow2FADialog(false);
    },
  });

  // Disable 2FA mutation
  const disable2FAMutation = useMutation({
    mutationFn: () => settingsAPI.disableTwoFactor(),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['security-settings'] });
    },
  });

  // Terminate session mutation
  const terminateSessionMutation = useMutation({
    mutationFn: (sessionId: string) => settingsAPI.terminateSession(sessionId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['active-sessions'] });
      setShowTerminateDialog(false);
      setSessionToTerminate(null);
    },
  });

  // Terminate all other sessions mutation
  const terminateAllMutation = useMutation({
    mutationFn: () => settingsAPI.terminateAllOtherSessions(),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['active-sessions'] });
    },
  });

  // Handle terminate session
  const handleTerminateSession = (session: ActiveSession) => {
    setSessionToTerminate(session);
    setShowTerminateDialog(true);
  };

  // Confirm terminate session
  const confirmTerminateSession = () => {
    if (sessionToTerminate) {
      terminateSessionMutation.mutate(sessionToTerminate.id);
    }
  };

  // Handle toggle 2FA
  const handleToggle2FA = () => {
    if (securitySettings?.two_factor_enabled) {
      if (confirm('Are you sure you want to disable two-factor authentication?')) {
        disable2FAMutation.mutate();
      }
    } else {
      setShow2FADialog(true);
    }
  };

  const isLoading = securityLoading || sessionsLoading || historyLoading;

  if (isLoading) {
    return (
      <PageWrapper title="Security Settings" breadcrumbs={[{ label: 'Settings', href: '/settings' }, { label: 'Security' }]}>
        <div className="flex items-center justify-center py-12">
          <div className="h-8 w-8 animate-spin rounded-full border-4 border-indigo-600 border-t-transparent" />
        </div>
      </PageWrapper>
    );
  }

  return (
    <PageWrapper
      title="Security Settings"
      description="Manage your account security"
      breadcrumbs={[{ label: 'Settings', href: '/settings' }, { label: 'Security' }]}
    >
      <div className="space-y-6 max-w-3xl">
        {/* Two-Factor Authentication */}
        <Card>
          <CardHeader>
            <CardTitle className="text-base flex items-center gap-2">
              <Shield className="h-5 w-5 text-gray-400" />
              Two-Factor Authentication
            </CardTitle>
            <CardDescription>
              Add an extra layer of security to your account
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-3">
                <div className={`h-10 w-10 rounded-full flex items-center justify-center ${
                  securitySettings?.two_factor_enabled ? 'bg-green-100' : 'bg-gray-100'
                }`}>
                  {securitySettings?.two_factor_enabled ? (
                    <ShieldCheck className="h-5 w-5 text-green-600" />
                  ) : (
                    <Shield className="h-5 w-5 text-gray-400" />
                  )}
                </div>
                <div>
                  <p className="font-medium text-gray-900">
                    {securitySettings?.two_factor_enabled ? 'Enabled' : 'Not Enabled'}
                  </p>
                  <p className="text-sm text-gray-500">
                    {securitySettings?.two_factor_enabled
                      ? `Using ${securitySettings.two_factor_method === 'app' ? 'authenticator app' : 'SMS'}`
                      : 'Protect your account with 2FA'}
                  </p>
                </div>
              </div>
              <Button
                variant={securitySettings?.two_factor_enabled ? 'outline' : 'default'}
                onClick={handleToggle2FA}
                isLoading={enable2FAMutation.isPending || disable2FAMutation.isPending}
              >
                {securitySettings?.two_factor_enabled ? 'Disable' : 'Enable'}
              </Button>
            </div>

            {!securitySettings?.two_factor_enabled && (
              <Alert variant="info">
                <AlertCircle className="h-4 w-4" />
                <AlertDescription>
                  We strongly recommend enabling two-factor authentication to protect your account.
                </AlertDescription>
              </Alert>
            )}
          </CardContent>
        </Card>

        {/* Active Sessions */}
        <Card>
          <CardHeader>
            <div className="flex items-center justify-between">
              <div>
                <CardTitle className="text-base flex items-center gap-2">
                  <Monitor className="h-5 w-5 text-gray-400" />
                  Active Sessions
                </CardTitle>
                <CardDescription>
                  Manage devices where you are currently logged in
                </CardDescription>
              </div>
              {sessions.filter((s: ActiveSession) => !s.is_current).length > 0 && (
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => terminateAllMutation.mutate()}
                  isLoading={terminateAllMutation.isPending}
                >
                  <LogOut className="h-4 w-4 mr-2" />
                  Sign Out All Others
                </Button>
              )}
            </div>
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              {sessions.length === 0 ? (
                <p className="text-sm text-gray-500 text-center py-4">
                  No active sessions found
                </p>
              ) : (
                sessions.map((session: ActiveSession) => {
                  const DeviceIcon = getDeviceIcon(session.device);
                  return (
                    <div
                      key={session.id}
                      className="flex items-center justify-between py-3 border-b border-gray-100 last:border-0"
                    >
                      <div className="flex items-center gap-3">
                        <div className="h-10 w-10 rounded-full bg-gray-100 flex items-center justify-center">
                          <DeviceIcon className="h-5 w-5 text-gray-600" />
                        </div>
                        <div>
                          <div className="flex items-center gap-2">
                            <p className="font-medium text-gray-900">{session.device}</p>
                            {session.is_current && (
                              <Badge variant="success" className="text-xs">Current</Badge>
                            )}
                          </div>
                          <div className="flex items-center gap-3 text-sm text-gray-500">
                            <span className="flex items-center gap-1">
                              <MapPin className="h-3 w-3" />
                              {session.location || session.ip_address}
                            </span>
                            <span className="flex items-center gap-1">
                              <Clock className="h-3 w-3" />
                              {formatRelativeTime(session.last_activity)}
                            </span>
                          </div>
                        </div>
                      </div>
                      {!session.is_current && (
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => handleTerminateSession(session)}
                          className="text-red-600 hover:text-red-700"
                        >
                          <LogOut className="h-4 w-4 mr-1" />
                          Sign Out
                        </Button>
                      )}
                    </div>
                  );
                })
              )}
            </div>
          </CardContent>
        </Card>

        {/* Login History */}
        <Card>
          <CardHeader>
            <CardTitle className="text-base flex items-center gap-2">
              <History className="h-5 w-5 text-gray-400" />
              Login History
            </CardTitle>
            <CardDescription>
              Recent login activity on your account
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              {loginHistory.length === 0 ? (
                <p className="text-sm text-gray-500 text-center py-4">
                  No login history available
                </p>
              ) : (
                loginHistory.map((item: LoginHistoryItem) => {
                  const DeviceIcon = getDeviceIcon(item.device);
                  return (
                    <div
                      key={item.id}
                      className="flex items-center gap-3 py-3 border-b border-gray-100 last:border-0"
                    >
                      <div className={`h-8 w-8 rounded-full flex items-center justify-center ${
                        item.success ? 'bg-green-100' : 'bg-red-100'
                      }`}>
                        {item.success ? (
                          <Check className="h-4 w-4 text-green-600" />
                        ) : (
                          <AlertCircle className="h-4 w-4 text-red-600" />
                        )}
                      </div>
                      <div className="flex-1 min-w-0">
                        <div className="flex items-center gap-2">
                          <p className="font-medium text-gray-900 text-sm">
                            {item.success ? 'Successful login' : 'Failed login attempt'}
                          </p>
                          {item.failure_reason && (
                            <span className="text-xs text-red-500">({item.failure_reason})</span>
                          )}
                        </div>
                        <div className="flex items-center gap-3 text-xs text-gray-500">
                          <span className="flex items-center gap-1">
                            <DeviceIcon className="h-3 w-3" />
                            {item.device} - {item.browser}
                          </span>
                        </div>
                        <div className="flex items-center gap-3 text-xs text-gray-400 mt-1">
                          <span className="flex items-center gap-1">
                            <MapPin className="h-3 w-3" />
                            {item.location || item.ip_address}
                          </span>
                          <span className="flex items-center gap-1">
                            <Clock className="h-3 w-3" />
                            {formatRelativeTime(item.timestamp)}
                          </span>
                        </div>
                      </div>
                    </div>
                  );
                })
              )}
            </div>

            {loginHistory.length > 0 && (
              <div className="mt-4 pt-4 border-t border-gray-200">
                <Button variant="outline" size="sm" className="w-full">
                  <ExternalLink className="h-4 w-4 mr-2" />
                  View Full History
                </Button>
              </div>
            )}
          </CardContent>
        </Card>

        {/* API Keys (Placeholder) */}
        <Card>
          <CardHeader>
            <CardTitle className="text-base flex items-center gap-2">
              <Key className="h-5 w-5 text-gray-400" />
              API Keys
            </CardTitle>
            <CardDescription>
              Manage API keys for integrations
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="text-center py-6">
              <Key className="h-12 w-12 mx-auto text-gray-300 mb-3" />
              <p className="text-gray-600 font-medium">API Keys Coming Soon</p>
              <p className="text-sm text-gray-500 mt-1">
                API key management will be available in a future update
              </p>
            </div>
          </CardContent>
        </Card>

        {/* Security Tips */}
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Security Tips</CardTitle>
          </CardHeader>
          <CardContent>
            <ul className="space-y-3">
              <li className="flex items-start gap-2 text-sm text-gray-600">
                <Check className="h-4 w-4 text-green-500 mt-0.5 flex-shrink-0" />
                Use a strong, unique password for your account
              </li>
              <li className="flex items-start gap-2 text-sm text-gray-600">
                <Check className="h-4 w-4 text-green-500 mt-0.5 flex-shrink-0" />
                Enable two-factor authentication for added security
              </li>
              <li className="flex items-start gap-2 text-sm text-gray-600">
                <Check className="h-4 w-4 text-green-500 mt-0.5 flex-shrink-0" />
                Regularly review your active sessions and sign out unused devices
              </li>
              <li className="flex items-start gap-2 text-sm text-gray-600">
                <Check className="h-4 w-4 text-green-500 mt-0.5 flex-shrink-0" />
                Report any suspicious activity immediately
              </li>
            </ul>
          </CardContent>
        </Card>
      </div>

      {/* 2FA Enable Dialog */}
      <Dialog
        isOpen={show2FADialog}
        onClose={() => setShow2FADialog(false)}
        title="Enable Two-Factor Authentication"
        size="sm"
      >
        <div className="space-y-4">
          <p className="text-sm text-gray-600">
            Choose how you want to receive verification codes:
          </p>
          <div className="space-y-3">
            <button
              type="button"
              onClick={() => enable2FAMutation.mutate('app')}
              disabled={enable2FAMutation.isPending}
              className="w-full flex items-center gap-3 p-3 rounded-lg border border-gray-200 hover:border-indigo-300 hover:bg-indigo-50 transition-colors text-left"
            >
              <Smartphone className="h-5 w-5 text-gray-400" />
              <div>
                <p className="font-medium text-gray-900">Authenticator App</p>
                <p className="text-xs text-gray-500">Use Google Authenticator or similar</p>
              </div>
            </button>
            <button
              type="button"
              onClick={() => enable2FAMutation.mutate('sms')}
              disabled={enable2FAMutation.isPending}
              className="w-full flex items-center gap-3 p-3 rounded-lg border border-gray-200 hover:border-indigo-300 hover:bg-indigo-50 transition-colors text-left"
            >
              <MobileIcon className="h-5 w-5 text-gray-400" />
              <div>
                <p className="font-medium text-gray-900">SMS</p>
                <p className="text-xs text-gray-500">Receive codes via text message</p>
              </div>
            </button>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setShow2FADialog(false)}>
              Cancel
            </Button>
          </DialogFooter>
        </div>
      </Dialog>

      {/* Terminate Session Dialog */}
      <Dialog
        isOpen={showTerminateDialog}
        onClose={() => {
          setShowTerminateDialog(false);
          setSessionToTerminate(null);
        }}
        title="Sign Out Device"
        size="sm"
      >
        <div className="space-y-4">
          <Alert variant="warning">
            <AlertCircle className="h-4 w-4" />
            <AlertDescription>
              The user on this device will be signed out immediately.
            </AlertDescription>
          </Alert>
          <p>
            Are you sure you want to sign out{' '}
            <strong>{sessionToTerminate?.device}</strong>?
          </p>
          <DialogFooter>
            <Button
              variant="outline"
              onClick={() => {
                setShowTerminateDialog(false);
                setSessionToTerminate(null);
              }}
            >
              Cancel
            </Button>
            <Button
              variant="destructive"
              isLoading={terminateSessionMutation.isPending}
              onClick={confirmTerminateSession}
            >
              Sign Out
            </Button>
          </DialogFooter>
        </div>
      </Dialog>
    </PageWrapper>
  );
}
