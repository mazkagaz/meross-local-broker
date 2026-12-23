// Modified or added for the MRS100 fork of ha-meross-local-broker (2026-12).
// Upstream: https://github.com/albertogeniola/ha-meross-local-broker (Apache-2.0).
import { Type } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { provideHttpClient, withInterceptorsFromDi, withXhr } from '@angular/common/http';
import { MatSnackBar } from '@angular/material/snack-bar';
import { environment } from '@env/environment';
import { AdminService } from './admin';

describe('AdminService', () => {
  let service: AdminService;
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [
        AdminService,
        { provide: MatSnackBar, useValue: { open: (): void => undefined } },
        provideHttpClient(withXhr(), withInterceptorsFromDi()),
        provideHttpClientTesting(),
      ],
    });
    service = TestBed.inject(AdminService);
    http = TestBed.inject(HttpTestingController as Type<HttpTestingController>);
  });

  afterEach(() => http.verify());

  it('requests the complete log when full is set', () => {
    service.getServiceLog('MQTT Service', true, true).subscribe();

    const request = http.expectOne(environment.backend + '/_admin_/services/MQTT Service/log?redacted=1&full=1');
    expect(request.request.method).toBe('GET');
    request.flush([]);
  });

  it('requests raw logs only when redaction is explicitly disabled', () => {
    service.getServiceLog('MQTT Service', false, false).subscribe();

    const request = http.expectOne(environment.backend + '/_admin_/services/MQTT Service/log?redacted=0');
    expect(request.request.method).toBe('GET');
    request.flush([]);
  });

  it('posts the agent secret rotation and maps the ok flag', () => {
    let result: boolean | undefined;
    service.rotateAgentSecret().subscribe((value) => (result = value));

    const request = http.expectOne(environment.backend + '/_admin_/agent/rotate-secret');
    expect(request.request.method).toBe('POST');
    request.flush({ ok: true });

    expect(result).toBeTrue();
  });

  it('posts revokeAll and maps the revoked count', () => {
    let result: number | null | undefined;
    service.revokeAllSessions().subscribe((value) => (result = value));

    const request = http.expectOne(environment.backend + '/_admin_/auth/revokeAll');
    expect(request.request.method).toBe('POST');
    request.flush({ revoked: 3 });

    expect(result).toBe(3);
  });

  it('maps a malformed revokeAll response to 0', () => {
    let result: number | null | undefined;
    service.revokeAllSessions().subscribe((value) => (result = value));

    const request = http.expectOne(environment.backend + '/_admin_/auth/revokeAll');
    expect(request.request.method).toBe('POST');
    request.flush({});

    expect(result).toBe(0);
  });
});
