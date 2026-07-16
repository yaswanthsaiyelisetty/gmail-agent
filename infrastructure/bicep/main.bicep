targetScope = 'subscription'

@allowed([
  'development'
  'staging'
  'production'
])
param environmentName string

param location string = 'centralindia'
param applicationName string = 'gmail-support-agent'

var suffix = uniqueString(subscription().id, environmentName, location)
var resourceGroupName = 'rg-${applicationName}-${environmentName}-${location}'

resource resourceGroup 'Microsoft.Resources/resourceGroups@2024-11-01' = {
  name: resourceGroupName
  location: location
  tags: {
    application: applicationName
    environment: environmentName
    managedBy: 'bicep'
  }
}

module observability './modules/observability.bicep' = {
  name: 'observability-${environmentName}'
  scope: resourceGroup
  params: {
    applicationName: applicationName
    environmentName: environmentName
    location: location
    suffix: suffix
  }
}

output resourceGroupName string = resourceGroup.name
output applicationInsightsConnectionString string = observability.outputs.applicationInsightsConnectionString
