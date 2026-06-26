export interface ThresholdConfig {
  currentRatioWarning: number
  currentRatioDanger: number
  debtAssetRatioWarning: number
  debtAssetRatioDanger: number
  roeWarning: number
  roeDanger: number
}

export interface ThresholdsState {
  thresholds: ThresholdConfig | null
  loading: boolean
  error: string | null
}

export const DEFAULT_THRESHOLDS: ThresholdConfig = {
  currentRatioWarning: 1.5,
  currentRatioDanger: 1.0,
  debtAssetRatioWarning: 70,
  debtAssetRatioDanger: 85,
  roeWarning: 5,
  roeDanger: 0,
}
