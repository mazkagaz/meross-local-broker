// Modified or added for the MRS100 fork of ha-meross-local-broker (2026-11).
// Upstream: https://github.com/albertogeniola/ha-meross-local-broker (Apache-2.0).
import { HttpClient, HttpHeaders, HttpParams } from '@angular/common/http';
import { Injectable } from '@angular/core';
import { Device, DeviceOnlineStatus } from '@app/model/device';
import { Event } from '@app/model/event';
import { User } from '@app/model/user';
import { Configuration } from '@app/model/configuration';
import { SubdeviceStore } from '@app/providers/subdevice';
import { ServiceStatus } from '@app/model/service';
import { Subdevice } from '@app/model/subdevice';
import { environment } from '@env/environment';
import { Observable, of } from 'rxjs';
import { catchError, tap, map } from 'rxjs/operators';
import { MatSnackBar as MatSnackBar } from '@angular/material/snack-bar';

/**
 * Interface for ADMIN apis
 */
@Injectable({
  providedIn: 'root',
})
export class AdminService {
  constructor(private http: HttpClient, private snackBar: MatSnackBar) {}

  /**
   * Handle Http operation that failed.
   * Let the app continue.
   * @param operation - name of the operation that failed
   * @param result - optional value to return as the observable result
   */
  private handleError<T>(operation = 'operation', result?: T) {
    return (error: any): Observable<T> => {
      console.error(error); // log to console instead
      let message: string = 'An error occurred.';

      // Check if an error is available from the data
      let data = error.error;
      if ('info' in data) {
        message = 'Error occurred: ' + data.info;
      }

      // Parse the HTTP result message
      this.snackBar.open(message, 'Dismiss', { duration: 2000 });
      return of(result as T);
    };
  }

  updateDevice(uuid: string, devicePatch: any): Observable<Device> {
    var headers = new HttpHeaders();
    headers.append('Content-Type', 'application/json; charset=utf-8');
    return this.http
      .put<any>(environment.backend + '/_admin_/devices/' + uuid, devicePatch, { headers })
      .pipe(
        map((device) => {
          // Convert date
          device.lastSeenTime = new Date(device.lastSeenTime);
          return device as Device;
        }, catchError(this.handleError<Device>('updateDevice', null)))
      );
  }

  deleteDevice(uuid: string): Observable<boolean> {
    return this.http.delete<any>(environment.backend + '/_admin_/devices/' + uuid).pipe(
      map(() => true),
      catchError(this.handleError<boolean>('deleteDevice', false))
    );
  }

  listDevices(): Observable<Device[]> {
    var headers = new HttpHeaders();
    headers.append('Content-Type', 'application/json; charset=utf-8');
    return this.http
      .get<any[]>(environment.backend + '/_admin_/devices', { headers })
      .pipe(
        map((devices) =>
          devices.map((device) => {
            // Convert date
            device.lastSeenTime = new Date(device.lastSeenTime);
            return device as Device;
          })
        ),
        catchError(this.handleError<Device[]>('listDevices', []))
      );
  }

  listSubdevices(): Observable<Subdevice[]> {
    var headers = new HttpHeaders();
    headers.append('Content-Type', 'application/json; charset=utf-8');
    return this.http
      .get<Subdevice[]>(environment.backend + '/_admin_/subdevices', { headers })
      .pipe(catchError(this.handleError<any[]>('listSubdevices', [])));
  }

  listServices(): Observable<ServiceStatus[]> {
    var headers = new HttpHeaders();
    headers.append('Content-Type', 'application/json; charset=utf-8');
    return this.http
      .get<ServiceStatus[]>(environment.backend + '/_admin_/services', { headers })
      .pipe(catchError(this.handleError<any[]>('listServices', [])));
  }

  getServiceLog(serviceName: string, redacted = false, full = false): Observable<string[]> {
    var headers = new HttpHeaders();
    headers.append('Content-Type', 'application/json; charset=utf-8');
    const params: string[] = [];
    params.push(redacted ? 'redacted=1' : 'redacted=0');
    if (full) {
      params.push('full=1');
    }
    const suffix = params.length > 0 ? '?' + params.join('&') : '';
    return this.http
      .get<string[]>(environment.backend + '/_admin_/services/' + serviceName + '/log' + suffix, { headers })
      .pipe(catchError(this.handleError('getServiceLog', [])));
  }

  getConfiguration(): Observable<Configuration | null> {
    var headers = new HttpHeaders();
    headers.append('Content-Type', 'application/json; charset=utf-8');
    return this.http
      .get<User | null>(environment.backend + '/_admin_/configuration', { headers })
      .pipe(catchError(this.handleError('getConfiguration', null)));
  }

  updateConfiguration(email: string, password: string): Observable<Configuration> {
    var headers = new HttpHeaders();
    headers.append('Content-Type', 'application/json; charset=utf-8');
    var data = {
      email: email,
      password: password,
    };

    return this.http
      .put<User | null>(environment.backend + '/_admin_/configuration', data, { headers })
      .pipe(catchError(this.handleError('updateConfiguration', null)));
  }

  getEvents(fromTimestamp?: Date, toTimestamp?: Date, limit?: number): Observable<Event[]> {
    var headers = new HttpHeaders();
    headers.append('Content-Type', 'application/json; charset=utf-8');
    let params = new HttpParams();
    if (fromTimestamp != null) {
      params = params.append('fromTimestamp', '' + fromTimestamp.getTime() / 1000);
    }
    if (toTimestamp != null) {
      params = params.append('toTimestamp', '' + toTimestamp.getTime() / 1000);
    }
    if (limit != null) {
      params = params.append('limit', '' + limit);
    }
    return this.http
      .get<Event[]>(environment.backend + '/_admin_/events', { headers: headers, params: params })
      .pipe(catchError(this.handleError('getEvents', null)));
  }

  private executeServiceCommand(serviceName: string, command: string): Observable<boolean> {
    var headers = new HttpHeaders();
    headers.append('Content-Type', 'application/json; charset=utf-8');
    return this.http
      .post<boolean>(
        environment.backend + '/_admin_/services/' + serviceName + '/execute/' + command.toUpperCase(),
        null,
        { headers }
      )
      .pipe(catchError(this.handleError('executeServiceCommand', null)));
  }

  stopService(serviceName: string): Observable<boolean> {
    return this.executeServiceCommand(serviceName, 'STOP');
  }

  startService(serviceName: string): Observable<boolean> {
    return this.executeServiceCommand(serviceName, 'START');
  }

  restartService(serviceName: string): Observable<boolean> {
    return this.executeServiceCommand(serviceName, 'RESTART');
  }

  rotateAgentSecret(): Observable<boolean> {
    var headers = new HttpHeaders();
    headers.append('Content-Type', 'application/json; charset=utf-8');
    return this.http
      .post<{ ok?: boolean }>(environment.backend + '/_admin_/agent/rotate-secret', null, { headers })
      .pipe(
        map((result) => !!result?.ok),
        catchError(this.handleError<boolean>('rotateAgentSecret', false))
      );
  }

  revokeAllSessions(): Observable<number | null> {
    var headers = new HttpHeaders();
    headers.append('Content-Type', 'application/json; charset=utf-8');
    return this.http
      .post<{ revoked?: number }>(environment.backend + '/_admin_/auth/revokeAll', null, { headers })
      .pipe(
        map((result) => (typeof result?.revoked === 'number' ? result.revoked : 0)),
        catchError(this.handleError<number | null>('revokeAllSessions', null))
      );
  }
}
