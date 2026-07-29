<template>
  <div class="restocking">
    <div class="page-header">
      <h2>{{ t('restocking.title') }}</h2>
      <p>{{ t('restocking.description') }}</p>
    </div>

    <div class="card">
      <div class="card-header">
        <h3 class="card-title">{{ t('restocking.budgetLabel') }}</h3>
      </div>
      <div class="budget-controls">
        <div class="budget-value">{{ currencySymbol }}{{ budget.toLocaleString() }}</div>
        <input
          type="range"
          min="1000"
          max="55000"
          step="500"
          v-model.number="budget"
          @input="onBudgetInput"
          class="budget-slider"
        />
      </div>
      <div v-if="recommendations" class="budget-summary">
        <div class="summary-item">
          <span class="summary-label">{{ t('restocking.totalCost') }}</span>
          <span class="summary-value">{{ currencySymbol }}{{ recommendations.total_cost.toLocaleString() }}</span>
        </div>
        <div class="summary-item">
          <span class="summary-label">{{ t('restocking.remainingBudget') }}</span>
          <span class="summary-value">{{ currencySymbol }}{{ recommendations.remaining_budget.toLocaleString() }}</span>
        </div>
      </div>
    </div>

    <div class="card">
      <div class="card-header">
        <h3 class="card-title">{{ t('restocking.recommendedItems') }}</h3>
      </div>

      <div v-if="loading" class="loading">{{ t('common.loading') }}</div>
      <div v-else-if="error" class="error">{{ error }}</div>
      <div v-else-if="recommendations && recommendations.items.length === 0" class="loading">
        {{ t('restocking.noItems') }}
      </div>
      <div v-else-if="recommendations" class="table-container">
        <table>
          <thead>
            <tr>
              <th>{{ t('restocking.table.sku') }}</th>
              <th>{{ t('restocking.table.itemName') }}</th>
              <th>{{ t('restocking.table.warehouse') }}</th>
              <th>{{ t('restocking.table.currentQty') }}</th>
              <th>{{ t('restocking.table.reorderPoint') }}</th>
              <th>{{ t('restocking.table.recommendedQty') }}</th>
              <th>{{ t('restocking.table.unitCost') }}</th>
              <th>{{ t('restocking.table.lineTotal') }}</th>
              <th>{{ t('restocking.table.funding') }}</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="item in recommendations.items" :key="item.sku">
              <td><strong>{{ item.sku }}</strong></td>
              <td>{{ translateProductName(item.name) }}</td>
              <td>{{ translateWarehouse(item.warehouse) }}</td>
              <td>{{ item.quantity_on_hand }}</td>
              <td>{{ item.reorder_point }}</td>
              <td><strong>{{ item.quantity }}</strong></td>
              <td>{{ currencySymbol }}{{ item.unit_cost.toLocaleString() }}</td>
              <td>{{ currencySymbol }}{{ item.line_total.toLocaleString() }}</td>
              <td>
                <span class="badge" :class="item.fully_funded ? 'success' : 'warning'">
                  {{ item.fully_funded ? t('restocking.fullyFunded') : t('restocking.partiallyFunded') }}
                </span>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <div class="card">
      <button
        class="place-order-btn"
        :disabled="submitting || !recommendations || recommendations.items.length === 0"
        @click="placeOrder"
      >
        {{ submitting ? t('restocking.placingOrder') : t('restocking.placeOrder') }}
      </button>

      <div v-if="submitSuccess" class="success-message">
        {{ t('restocking.orderSuccess', { orderNumber: submitSuccess.order_number }) }}
      </div>
      <div v-else-if="submitError" class="error">{{ submitError }}</div>
    </div>
  </div>
</template>

<script>
import { ref, computed, onMounted } from 'vue'
import { api } from '../api'
import { useI18n } from '../composables/useI18n'

export default {
  name: 'Restocking',
  setup() {
    const { t, currentCurrency, translateProductName, translateWarehouse } = useI18n()

    const currencySymbol = computed(() => {
      return currentCurrency.value === 'JPY' ? '¥' : '$'
    })

    const budget = ref(15000)
    const loading = ref(false)
    const error = ref(null)
    const recommendations = ref(null)

    const submitting = ref(false)
    const submitError = ref(null)
    const submitSuccess = ref(null)

    const loadRecommendations = async () => {
      loading.value = true
      error.value = null
      try {
        const result = await api.getRestockRecommendations(budget.value)
        recommendations.value = result
      } catch (err) {
        error.value = 'Failed to load restock recommendations: ' + err.message
      } finally {
        loading.value = false
      }
    }

    let debounceTimer = null
    const onBudgetInput = () => {
      if (debounceTimer) clearTimeout(debounceTimer)
      debounceTimer = setTimeout(() => {
        loadRecommendations()
      }, 400)
    }

    const placeOrder = async () => {
      submitting.value = true
      submitError.value = null
      submitSuccess.value = null
      try {
        const order = await api.createRestockOrder(budget.value)
        submitSuccess.value = order
        await loadRecommendations()
      } catch (err) {
        submitError.value = err.response?.data?.detail || t('restocking.orderError')
      } finally {
        submitting.value = false
      }
    }

    onMounted(() => loadRecommendations())

    return {
      t,
      currencySymbol,
      translateProductName,
      translateWarehouse,
      budget,
      loading,
      error,
      recommendations,
      onBudgetInput,
      submitting,
      submitError,
      submitSuccess,
      placeOrder
    }
  }
}
</script>

<style scoped>
.budget-controls {
  display: flex;
  align-items: center;
  gap: 1.5rem;
  padding: 0.5rem 0;
}

.budget-value {
  font-size: 1.5rem;
  font-weight: 700;
  color: #0f172a;
  min-width: 120px;
}

.budget-slider {
  flex: 1;
  height: 6px;
  border-radius: 3px;
  background: #e2e8f0;
  outline: none;
  -webkit-appearance: none;
  appearance: none;
}

.budget-slider::-webkit-slider-thumb {
  -webkit-appearance: none;
  appearance: none;
  width: 18px;
  height: 18px;
  border-radius: 50%;
  background: #2563eb;
  cursor: pointer;
  border: 2px solid white;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.2);
}

.budget-slider::-moz-range-thumb {
  width: 18px;
  height: 18px;
  border-radius: 50%;
  background: #2563eb;
  cursor: pointer;
  border: 2px solid white;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.2);
}

.budget-summary {
  display: flex;
  gap: 2rem;
  margin-top: 1rem;
  padding-top: 1rem;
  border-top: 1px solid #f1f5f9;
}

.summary-item {
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
}

.summary-label {
  font-size: 0.813rem;
  color: #64748b;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.05em;
}

.summary-value {
  font-size: 1.25rem;
  font-weight: 700;
  color: #0f172a;
}

.place-order-btn {
  background: #2563eb;
  color: white;
  border: none;
  border-radius: 8px;
  padding: 0.75rem 1.5rem;
  font-size: 0.938rem;
  font-weight: 600;
  cursor: pointer;
  transition: background 0.2s ease;
}

.place-order-btn:hover:not(:disabled) {
  background: #1d4ed8;
}

.place-order-btn:disabled {
  background: #cbd5e1;
  cursor: not-allowed;
}

.success-message {
  background: #f0fdf4;
  border: 1px solid #bbf7d0;
  color: #166534;
  padding: 1rem;
  border-radius: 8px;
  margin-top: 1rem;
  font-size: 0.938rem;
}
</style>
