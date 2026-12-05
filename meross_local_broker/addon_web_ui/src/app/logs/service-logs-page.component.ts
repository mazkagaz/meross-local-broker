// Modified or added for the MRS100 fork of ha-meross-local-broker (2026-11).
// Upstream: https://github.com/albertogeniola/ha-meross-local-broker (Apache-2.0).
import {
  Component,
  ElementRef,
  EventEmitter,
  Input,
  OnDestroy,
  OnInit,
  Output,
  ViewChild,
  ChangeDetectionStrategy,
} from '@angular/core';
import { MatSnackBar as MatSnackBar } from '@angular/material/snack-bar';
import { Subscription } from 'rxjs';
import { ServiceStatus } from '@app/model/service';
import { ServiceStore } from '@app/providers/service';
import { saveBlob } from '@app/util/download';

type LogLevel = 'debug' | 'info' | 'warning' | 'error';
type LevelFilter = 'all' | LogLevel;

interface LogSegment {
  text: string;
  match: boolean;
}

interface LogLine {
  text: string;
  severity: '' | 'warning' | 'error';
  level: LogLevel;
  segments: LogSegment[];
}

/** Full-page viewer for one service log at a time, styled after HA's log page. */
@Component({
  selector: 'app-service-logs-page',
  template: `
    <div class="page">
      <div class="header">
        <button mat-icon-button (click)="close()" matTooltip="Back" aria-label="Back to home">
          <mat-icon>arrow_back</mat-icon>
        </button>
        <span class="title">Logs</span>
      </div>

      <nav mat-tab-nav-bar class="tabs" [tabPanel]="tabPanel">
        @for (service of services; track service; let i = $index) {
        <a mat-tab-link [active]="i === selectedIndex" (click)="selectTab(i)">
          {{ serviceShortName(service) }}
        </a>
        }
      </nav>

      <mat-tab-nav-panel #tabPanel>
        <div class="toolbar">
          <button
            mat-icon-button
            type="button"
            (click)="togglePause()"
            [matTooltip]="paused ? 'Resume' : 'Pause'"
            aria-label="Pause or resume"
          >
            <mat-icon>{{ paused ? 'play_arrow' : 'pause' }}</mat-icon>
          </button>
          <button
            mat-icon-button
            type="button"
            (click)="toggleWrap()"
            [matTooltip]="wrap ? 'Disable line wrapping' : 'Wrap lines'"
            aria-label="Toggle line wrapping"
          >
            <mat-icon>wrap_text</mat-icon>
          </button>
          <button
            mat-icon-button
            type="button"
            [cdkCopyToClipboard]="text"
            (cdkCopyToClipboardCopied)="onCopied($event)"
            matTooltip="Copy visible logs"
            aria-label="Copy visible logs"
          >
            <mat-icon>content_copy</mat-icon>
          </button>
          <button
            mat-icon-button
            type="button"
            (click)="downloadLogs()"
            matTooltip="Download full log"
            aria-label="Download full log"
          >
            <mat-icon>file_download</mat-icon>
          </button>
          <button
            mat-icon-button
            type="button"
            (click)="downloadRedactedLogs()"
            matTooltip="Download redacted log"
            aria-label="Download redacted log"
          >
            <svg class="redacted-icon" viewBox="0 -960 960 960" aria-hidden="true" focusable="false">
              <path
                d="M312-240q-51 0-97.5-18T131-311q-48-45-69.5-106.5T40-545q0-78 38-126.5T189-720q14 0 26.5 2.5T241-710l239 89 239-89q13-5 25.5-7.5T771-720q73 0 111 48.5T920-545q0 66-21.5 127.5T829-311q-37 35-83.5 53T648-240q-66 0-112-30l-46-30h-20l-46 30q-46 30-112 30Zm0-80q37 0 69-17.5t59-42.5h80q27 25 59 42.5t69 17.5q36 0 69.5-12.5T777-371q34-34 48.5-80t14.5-94q0-41-17-68.5T769-640q-3 0-22 4L480-536 213-636q-5-2-10.5-3t-11.5-1q-37 0-54 27t-17 68q0 49 14.5 95t49.5 80q26 25 59 37.5t69 12.5Zm49-60q37 0 58-16.5t21-45.5q0-49-64.5-93.5T239-580q-37 0-58 16.5T160-518q0 49 64.5 93.5T361-380Zm-6-60q-38 0-82.5-25T220-516q5-2 11.5-3.5T245-521q38 0 82.5 25.5T380-444q-5 2-11.5 3t-13.5 1Zm244 61q72 0 136.5-45t64.5-94q0-29-20.5-46T721-581q-72 0-136.5 45T520-442q0 29 21 46t58 17Zm6-61q-7 0-13-1t-11-3q8-26 52.5-51t82.5-25q7 0 13 1t11 3q-8 26-52.5 51T605-440Zm-125-40Z"
              />
            </svg>
          </button>

          <mat-form-field class="search" appearance="outline">
            <mat-label>Search</mat-label>
            <input matInput [(ngModel)]="searchText" (ngModelChange)="applyFilters()" aria-label="Search log lines" />
            @if (searchText) {
            <ng-container ngProjectAs="[matSuffix], [matIconSuffix]">
              <button mat-icon-button matSuffix type="button" (click)="clearSearch()" aria-label="Clear search">
                <mat-icon>close</mat-icon>
              </button>
            </ng-container>
            }
          </mat-form-field>

          <mat-form-field class="level" appearance="outline">
            <mat-label>Level</mat-label>
            <mat-select [(ngModel)]="levelFilter" (selectionChange)="applyFilters()" aria-label="Filter by log level">
              <mat-option value="all">All</mat-option>
              <mat-option value="debug">Debug</mat-option>
              <mat-option value="info">Info</mat-option>
              <mat-option value="warning">Warning</mat-option>
              <mat-option value="error">Error</mat-option>
            </mat-select>
          </mat-form-field>

          <span class="spacer"></span>

          <span class="counter">{{ logLines.length }} / {{ totalCount }} lines</span>
          @if (paused) {
          <span class="paused-label">Paused</span>
          }
        </div>

        <div class="logs" [class.wrap]="wrap" #logsContainer>
          @for (line of logLines; track line) {
          <div class="log-line" [class.warning]="line.severity === 'warning'" [class.error]="line.severity === 'error'">
            <span class="line-text"
              >@for (segment of line.segments; track segment) {<span
                [class.match]="segment.match"
                [textContent]="segment.text"
              ></span
              >}</span
            >
          </div>
          } @if (logLines.length === 0) {
          <div class="empty">No matching log lines.</div>
          }
        </div>
      </mat-tab-nav-panel>
    </div>
  `,
  styles: [
    `
      .page {
        display: flex;
        flex-direction: column;
        width: 100%;
        box-sizing: border-box;
      }

      :host {
        color: var(--primary-text-color, #212121);
      }

      .header {
        display: flex;
        align-items: center;
        gap: 8px;
        color: var(--primary-text-color, #212121);
      }

      .title {
        font-size: 20px;
        font-weight: 500;
      }

      .tabs {
        margin-bottom: 4px;
      }

      .tabs ::ng-deep .mdc-tab__text-label {
        color: var(--primary-text-color, #212121) !important;
        opacity: 1;
      }

      .tabs ::ng-deep .mdc-tab--active .mdc-tab__text-label {
        color: var(--primary-color, #3f51b5) !important;
      }

      .toolbar button {
        color: var(--primary-text-color, #212121);
      }

      .toolbar ::ng-deep .mat-mdc-form-field {
        --mdc-outlined-text-field-label-text-color: var(--secondary-text-color, #727272);
        --mdc-outlined-text-field-input-text-color: var(--primary-text-color, #212121);
        --mdc-outlined-text-field-outline-color: var(--divider-color, #ddd);
      }

      .toolbar {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 2px 6px;
        padding: 0 8px 4px;
      }

      .spacer {
        flex: 1 1 auto;
      }

      .search {
        width: 180px;
      }

      .level {
        width: 110px;
      }

      .counter,
      .paused-label {
        color: var(--secondary-text-color, #727272);
        font-size: 12px;
        white-space: nowrap;
      }

      .paused-label {
        color: var(--warning-color, #ffa600);
      }

      .logs {
        height: calc(100vh - 280px);
        min-height: 240px;
        overflow: auto;
        padding: 8px 12px;
        background: var(--ha-card-background, var(--card-background-color, #fff));
        color: var(--primary-text-color, #212121);
        border: 1px solid var(--ha-card-border-color, var(--divider-color, #e0e0e0));
        border-radius: var(--ha-card-border-radius, 4px);
        font-family: var(--code-font-family, 'Roboto Mono', monospace);
        font-size: 12px;
        user-select: text;
      }

      .log-line {
        line-height: 1.35;
        white-space: normal;
        min-height: 0;
        margin: 0;
        padding: 0;
      }

      .redacted-icon {
        display: block;
        width: 24px;
        height: 24px;
        fill: currentColor;
      }

      .line-text {
        font-size: 0;
      }

      .line-text > span {
        font-size: 12px;
        white-space: pre;
      }

      .logs.wrap .line-text > span {
        white-space: pre-wrap;
        word-break: break-word;
      }

      .log-line.warning {
        color: var(--warning-color, #ffa600);
      }

      .log-line.error {
        color: var(--error-color, #db4437);
      }

      .match {
        background: var(--mark-color, rgba(255, 214, 0, 0.35));
        border-radius: 2px;
      }

      .empty {
        color: var(--secondary-text-color, #727272);
        font-style: italic;
      }
    `,
  ],
  changeDetection: ChangeDetectionStrategy.Eager,
  standalone: false,
})
export class ServiceLogsPageComponent implements OnInit, OnDestroy {
  @Input() services: ServiceStatus[] = [];
  @Input() initialService: string;
  @Output() closed = new EventEmitter<void>();

  @ViewChild('logsContainer') logsContainer?: ElementRef<HTMLElement>;

  selectedIndex = 0;
  logLines: LogLine[] = [];
  text = '';
  paused = false;
  wrap = false;
  searchText = '';
  levelFilter: LevelFilter = 'all';
  totalCount = 0;

  private latestLines: string[] = [];
  private subscription?: Subscription;

  constructor(private store: ServiceStore, private snackBar: MatSnackBar) {}

  ngOnInit(): void {
    const index = this.services.findIndex((service) => service.name === this.initialService);
    this.selectedIndex = index >= 0 ? index : 0;
    this.followSelectedService();
  }

  ngOnDestroy(): void {
    this.unsubscribeLogs();
  }

  serviceShortName(service: ServiceStatus): string {
    return service.name.replace(' Service', '').replace('Local ', '');
  }

  selectTab(index: number): void {
    if (index === this.selectedIndex) {
      return;
    }
    this.selectedIndex = index;
    this.followSelectedService();
  }

  togglePause(): void {
    this.paused = !this.paused;
    if (!this.paused) {
      this.render();
    }
  }

  toggleWrap(): void {
    this.wrap = !this.wrap;
  }

  clearSearch(): void {
    this.searchText = '';
    this.applyFilters();
  }

  applyFilters(): void {
    this.render();
  }

  close(): void {
    this.closed.emit();
  }

  downloadLogs(): void {
    const service = this.services[this.selectedIndex];
    if (!service) {
      return;
    }
    this.store.fetchServiceLogs(service.name, false, true).subscribe((lines) => {
      this.saveLogs(lines, '');
    });
  }

  downloadRedactedLogs(): void {
    const service = this.services[this.selectedIndex];
    if (!service) {
      return;
    }
    this.store.fetchServiceLogs(service.name, true, true).subscribe((lines) => {
      this.saveLogs(lines, '-redacted');
    });
  }

  private saveLogs(rawLines: string[], suffix: string): void {
    const lines = rawLines.map((raw) => this.cleanLine(raw));
    const blob = new Blob([lines.join('\n')], { type: 'text/plain;charset=utf-8' });
    const name = (this.services[this.selectedIndex]?.name || 'logs').replace(/[^a-z0-9._-]+/gi, '_');
    saveBlob(blob, `${name}${suffix}.log`);
  }

  onCopied(copied: boolean): void {
    if (copied) {
      this.snackBar.open('Logs copied to clipboard.', 'ok', { duration: 2000 });
    }
  }

  private get filtering(): boolean {
    return this.searchText.trim().length > 0 || this.levelFilter !== 'all';
  }

  private followSelectedService(): void {
    this.unsubscribeLogs();
    const service = this.services[this.selectedIndex];
    this.latestLines = [];
    this.logLines = [];
    this.text = '';
    this.totalCount = 0;
    if (!service) {
      return;
    }
    this.subscription = this.store.followServiceLogs(service.name).subscribe((lines) => {
      this.latestLines = lines;
      if (!this.paused) {
        this.render();
      }
    });
  }

  private unsubscribeLogs(): void {
    if (this.subscription) {
      this.subscription.unsubscribe();
      this.subscription = undefined;
    }
  }

  private render(): void {
    const element = this.logsContainer?.nativeElement;
    const follow =
      !this.paused &&
      !this.filtering &&
      (!element || element.scrollHeight - element.scrollTop - element.clientHeight < 40);

    const search = this.searchText.trim().toLowerCase();
    const allLines = this.latestLines.map((raw) => this.toLogLine(raw));
    this.totalCount = allLines.length;
    this.logLines = allLines
      .filter((line) => this.levelFilter === 'all' || line.level === this.levelFilter)
      .filter((line) => !search || line.text.toLowerCase().includes(search))
      .map((line) => ({ ...line, segments: this.segment(line.text, search) }));
    this.text = this.logLines.map((line) => line.text).join('\n');

    if (follow) {
      setTimeout(() => {
        const container = this.logsContainer?.nativeElement;
        if (container) {
          container.scrollTop = container.scrollHeight;
        }
      });
    }
  }

  private segment(text: string, search: string): LogSegment[] {
    if (!search) {
      return [{ text, match: false }];
    }
    const lower = text.toLowerCase();
    const segments: LogSegment[] = [];
    let from = 0;
    while (from < text.length) {
      const at = lower.indexOf(search, from);
      if (at < 0) {
        segments.push({ text: text.slice(from), match: false });
        break;
      }
      if (at > from) {
        segments.push({ text: text.slice(from, at), match: false });
      }
      segments.push({ text: text.substr(at, search.length), match: true });
      from = at + search.length;
    }
    return segments.length > 0 ? segments : [{ text, match: false }];
  }

  private toLogLine(raw: string): LogLine {
    const text = this.cleanLine(raw);
    if (/\b(error|fatal|critical|crit)\b/i.test(text)) {
      return { text, severity: 'error', level: 'error', segments: [] };
    }
    if (/\b(warn|warning)\b/i.test(text)) {
      return { text, severity: 'warning', level: 'warning', segments: [] };
    }
    if (/\bdebug\b/i.test(text)) {
      return { text, severity: '', level: 'debug', segments: [] };
    }
    return { text, severity: '', level: 'info', segments: [] };
  }

  private cleanLine(raw: string): string {
    return raw.replace(/\x1B\[[0-?]*[ -/]*[@-~]/g, '').replace(/[\r\n]+$/, '');
  }
}
