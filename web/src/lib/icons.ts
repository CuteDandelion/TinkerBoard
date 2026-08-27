import { flattenCollections } from '@isoflow/isopacks/dist/utils'
import type { ProcessedCollection } from '@isoflow/isopacks/dist/types'
import awsIsopack from '@isoflow/isopacks/dist/aws'
import azureIsopack from '@isoflow/isopacks/dist/azure'
import gcpIsopack from '@isoflow/isopacks/dist/gcp'
import isoflowIsopack from '@isoflow/isopacks/dist/isoflow'
import kubernetesIsopack from '@isoflow/isopacks/dist/kubernetes'
import type { Icon } from 'fossflow'

function asCollection(mod: unknown): ProcessedCollection {
  let current = mod
  for (let i = 0; i < 3; i += 1) {
    if (
      current &&
      typeof current === 'object' &&
      Array.isArray((current as ProcessedCollection).icons)
    ) {
      return current as ProcessedCollection
    }
    if (current && typeof current === 'object' && 'default' in current) {
      current = (current as { default: unknown }).default
      continue
    }
    break
  }
  throw new Error('invalid isopack module')
}

export const ICONS: Icon[] = flattenCollections([
  asCollection(isoflowIsopack),
  asCollection(awsIsopack),
  asCollection(azureIsopack),
  asCollection(gcpIsopack),
  asCollection(kubernetesIsopack),
])
